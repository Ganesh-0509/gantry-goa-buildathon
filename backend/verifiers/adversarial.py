"""Layer 2: Adversarial LLM auditor for semantic verification."""
import time
import json
from typing import Optional
from anthropic import Anthropic, APIError


class AuditResult:
    """Result from adversarial audit."""

    def __init__(
        self,
        verdict: str,
        reason: str,
        confidence: float = 0.0,
        latency_ms: int = 0,
        tokens_used: Optional[int] = None,
        cost_usd: Optional[float] = None
    ):
        self.verdict = verdict  # PASS, FAIL, or SKIP
        self.reason = reason
        self.confidence = confidence
        self.latency_ms = latency_ms
        self.tokens_used = tokens_used
        self.cost_usd = cost_usd


class AdversarialAuditor:
    """Adversarial LLM auditor that checks for semantic correctness.

    Uses Claude to perform deep semantic analysis of worker outputs,
    catching issues that deterministic checks miss.
    """

    # Claude Haiku 3.5 pricing (per 1M tokens)
    INPUT_COST_PER_1M = 0.80
    OUTPUT_COST_PER_1M = 4.00

    # Prompt template from spec
    AUDITOR_PROMPT = """You are an adversarial auditor. Your job is to find discrepancies
between what the Worker CLAIMED vs what the RAW OUTPUT actually contains.

Worker Claim:
{worker_claim}

Raw Tool Output:
{raw_output}

Deterministic Checks (Already Passed):
- Schema: Valid
- Record Count: Matches
- HTTP Status: All 200/201
- Regex: All fields valid

Your Adversarial Checks:
1. SEMANTIC CORRECTNESS: Does the content make sense? (e.g., "extracted 10 emails" but output has 10 phone numbers)
2. LOGICAL CONSISTENCY: Do related fields match? (e.g., "user_age: 25" but "birth_year: 1950")
3. COMPLETENESS: Are there obvious gaps? (e.g., claimed "all customer names" but many records have null names)
4. HALLUCINATION: Did Worker invent data not in raw output?

Output JSON:
{{
  "verdict": "PASS" | "FAIL",
  "reason": "Specific discrepancy found or 'No semantic issues detected'",
  "confidence": 0.0-1.0,
  "flagged_records": ["record_id_1", "record_id_2"]
}}

Be ruthless. If you find ANY semantic issue, verdict = FAIL.
"""

    def __init__(self, api_key: str):
        """Initialize adversarial auditor.

        Args:
            api_key: Anthropic API key
        """
        self.api_key = api_key
        self.client = Anthropic(api_key=api_key)

    def audit(self, worker_output) -> AuditResult:
        """Perform adversarial audit of worker output.

        Args:
            worker_output: WorkerOutput from worker agent

        Returns:
            AuditResult with verdict, reason, and confidence
        """
        start_time = time.time()

        try:
            # Format prompt with worker claim and raw output
            prompt = self._format_prompt(worker_output)

            # Call Anthropic API
            response = self.client.messages.create(
                model="claude-3-5-haiku-20241022",  # Claude Haiku 3.5
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            # Calculate latency
            latency_ms = int((time.time() - start_time) * 1000)

            # Extract token usage
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            total_tokens = input_tokens + output_tokens

            # Calculate cost
            cost_usd = (
                (input_tokens / 1_000_000) * self.INPUT_COST_PER_1M +
                (output_tokens / 1_000_000) * self.OUTPUT_COST_PER_1M
            )

            # Parse response
            response_text = response.content[0].text
            audit_data = self._parse_response(response_text)

            return AuditResult(
                verdict=audit_data["verdict"],
                reason=audit_data["reason"],
                confidence=audit_data["confidence"],
                latency_ms=latency_ms,
                tokens_used=total_tokens,
                cost_usd=cost_usd
            )

        except APIError as e:
            # Handle API errors gracefully
            latency_ms = int((time.time() - start_time) * 1000)
            return AuditResult(
                verdict="SKIP",
                reason=f"API error: {str(e)}",
                confidence=0.0,
                latency_ms=latency_ms
            )

        except Exception as e:
            # Handle any other errors gracefully
            latency_ms = int((time.time() - start_time) * 1000)
            return AuditResult(
                verdict="SKIP",
                reason=f"Audit failed: {str(e)}",
                confidence=0.0,
                latency_ms=latency_ms
            )

    def _format_prompt(self, worker_output) -> str:
        """Format the auditor prompt with worker data.

        Args:
            worker_output: WorkerOutput from worker agent

        Returns:
            Formatted prompt string
        """
        claim = json.dumps(worker_output.claim, indent=2)
        raw = json.dumps(worker_output.raw_output, indent=2)

        return self.AUDITOR_PROMPT.format(
            worker_claim=claim,
            raw_output=raw
        )

    def _parse_response(self, response_text: str) -> dict:
        """Parse and validate JSON response from Claude.

        Args:
            response_text: Raw response text from Claude

        Returns:
            Dict with verdict, reason, confidence

        Strict validation rules:
        - verdict: Must be exactly "PASS" or "FAIL" (case-insensitive)
        - reason: Must be non-empty string
        - confidence: Must be finite float in range [0.0, 1.0]

        Invalid/incomplete responses return SKIP (not FAIL) to avoid
        triggering unnecessary repair attempts for parser failures.
        """
        try:
            # Try to extract JSON from response
            # Claude might wrap it in markdown code blocks
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                json_text = response_text[start:end].strip()
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                json_text = response_text[start:end].strip()
            else:
                json_text = response_text.strip()

            # Parse JSON
            data = json.loads(json_text)

            # Validate required fields exist
            if "verdict" not in data:
                return {
                    "verdict": "SKIP",
                    "reason": "Audit response missing required 'verdict' field",
                    "confidence": 0.0
                }

            if "reason" not in data:
                return {
                    "verdict": "SKIP",
                    "reason": "Audit response missing required 'reason' field",
                    "confidence": 0.0
                }

            if "confidence" not in data:
                return {
                    "verdict": "SKIP",
                    "reason": "Audit response missing required 'confidence' field",
                    "confidence": 0.0
                }

            # Validate verdict
            verdict = str(data["verdict"]).strip().upper()
            if verdict not in ["PASS", "FAIL"]:
                return {
                    "verdict": "SKIP",
                    "reason": f"Audit response has unknown verdict '{data['verdict']}' (expected PASS or FAIL)",
                    "confidence": 0.0
                }

            # Validate reason
            reason = str(data["reason"]).strip()
            if not reason:
                return {
                    "verdict": "SKIP",
                    "reason": "Audit response has empty reason field",
                    "confidence": 0.0
                }

            # Validate confidence
            try:
                confidence = float(data["confidence"])

                # Check for non-finite values (NaN, Infinity)
                if not (0.0 <= confidence <= 1.0):
                    return {
                        "verdict": "SKIP",
                        "reason": f"Audit confidence {confidence} outside valid range [0.0, 1.0]",
                        "confidence": 0.0
                    }

                # Additional check for NaN (NaN doesn't equal itself)
                if confidence != confidence:
                    return {
                        "verdict": "SKIP",
                        "reason": "Audit confidence is NaN (not a number)",
                        "confidence": 0.0
                    }

            except (ValueError, TypeError) as e:
                return {
                    "verdict": "SKIP",
                    "reason": f"Audit confidence is not a valid number: {str(e)}",
                    "confidence": 0.0
                }

            # All validation passed
            return {
                "verdict": verdict,
                "reason": reason,
                "confidence": confidence
            }

        except json.JSONDecodeError as e:
            # Invalid JSON - auditor failed to provide parseable response
            return {
                "verdict": "SKIP",
                "reason": f"Audit response is not valid JSON: {str(e)}",
                "confidence": 0.0
            }

        except Exception as e:
            # Unexpected parsing error
            return {
                "verdict": "SKIP",
                "reason": f"Unexpected error parsing audit response: {str(e)}",
                "confidence": 0.0
            }

    def audit_invoices(self, candidate: list[dict], trusted: list[dict]) -> dict:
        """Perform adversarial audit of invoice reconciliation.

        This is invoice-specific semantic verification that runs AFTER
        deterministic checks have passed. It catches semantic issues like:
        - Description/vendor swaps
        - Currency inconsistencies
        - Logical contradictions in invoice data

        Args:
            candidate: List of candidate invoice dicts from agent
            trusted: List of trusted invoice dicts from independent source

        Returns:
            Dict with verdict, reason, confidence, latency_ms
        """
        start_time = time.time()

        try:
            # Invoice-specific prompt
            prompt = f"""You are auditing invoice reconciliation. The candidate invoices have already passed deterministic checks (count, amount, ID multiplicity). Your job is to find SEMANTIC issues.

Trusted Source (Independent):
{json.dumps(trusted, indent=2)}

Agent's Candidate Output:
{json.dumps(candidate, indent=2)}

Deterministic Checks Already Passed:
- Record count matches
- Total amount matches
- No duplicate/missing IDs
- Per-ID amounts match

Your Adversarial Semantic Checks:
1. SEMANTIC CORRECTNESS: Do descriptions/vendors make sense? Any obvious swaps?
2. CURRENCY/PRECISION: Are amounts in correct format? Any currency inconsistencies?
3. LOGICAL CONSISTENCY: Do invoice IDs match their amounts logically?
4. COMPLETENESS: Any semantic information missing that should be present?

Output JSON:
{{
  "verdict": "PASS" | "FAIL",
  "reason": "Specific semantic issue or 'No semantic discrepancies detected'",
  "confidence": 0.0-1.0
}}

Be ruthless. If you find ANY semantic issue, verdict = FAIL."""

            # Call Anthropic API
            response = self.client.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            )

            # Calculate latency
            latency_ms = int((time.time() - start_time) * 1000)

            # Extract token usage
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            total_tokens = input_tokens + output_tokens

            # Calculate cost
            cost_usd = (
                (input_tokens / 1_000_000) * self.INPUT_COST_PER_1M +
                (output_tokens / 1_000_000) * self.OUTPUT_COST_PER_1M
            )

            # Parse response
            response_text = response.content[0].text
            audit_data = self._parse_response(response_text)

            return {
                "verdict": audit_data["verdict"],
                "reason": audit_data["reason"],
                "confidence": audit_data["confidence"],
                "latency_ms": latency_ms,
                "tokens_used": total_tokens,
                "cost_usd": cost_usd
            }

        except APIError as e:
            # Handle API errors gracefully
            latency_ms = int((time.time() - start_time) * 1000)
            return {
                "verdict": "SKIP",
                "reason": f"API error: {str(e)}",
                "confidence": 0.0,
                "latency_ms": latency_ms
            }

        except Exception as e:
            # Handle any other errors gracefully
            latency_ms = int((time.time() - start_time) * 1000)
            return {
                "verdict": "SKIP",
                "reason": f"Audit failed: {str(e)}",
                "confidence": 0.0,
                "latency_ms": latency_ms
            }
