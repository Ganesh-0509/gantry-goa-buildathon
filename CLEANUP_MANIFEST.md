# Repository Cleanup Manifest
**Date:** 2026-12-31  
**Branch:** main  
**Commit Before Cleanup:** d9bb0c0

---

## Files to Remove from Git Tracking

### Unrelated Presentations (Preserved Locally in archive/)
- `27383_TG10_Presentation Round.pptx.pptx` (18MB) - Unrelated TG10 presentation
- `57.pptx` (12MB) - Unrelated presentation, no clear ownership
- `SIH26123 FutureForge_1.pptx` (12MB) - SIH competition presentation (different event)
- `AgentGuard-Simple-Explanation.pdf` (14KB) - Old explainer, superseded by deck

**Action:** Move to `archive/unrelated-presentations/`, remove from Git

### Old AgentGuard Branding
- `AgentGuard-Goa-Buildathon-2027-Template.pptx` (183KB) - Old template before Gantry rebrand

**Action:** Move to `archive/old-branding/`, remove from Git

### Duplicate/Outdated Documentation
- `COMPLETION_REPORT.md` - Old completion report with outdated info
- `Gantry-Implementation-Guide (1).md` - Duplicate implementation guide (note the " (1)")
- `README-IMPLEMENTATION.md` - Merged into main README
- `README-SUBMISSION.md` - Merged into main README
- `PROJECT_CONTEXT.md` - Outdated project context
- `PROJECT_STATUS.md` - Superseded by docs/IMPLEMENTATION_STATUS.md
- `INTEGRATION.md` - Outdated integration guide
- `pain-points-research.md` - Early research notes
- `Goa-Buildathon-Design-System-COMPLETE.md` - Design notes, not user-facing

**Action:** Move to `archive/old-docs/`, remove from Git

### Temporary/Development Files
- `build_slide1.py` - One-off script for slide generation
- `create_template_ppt.py` - Template generation script
- `generate_gantry_logo.py` - Logo generation script
- `place_gantry_logo_template.py` - Logo placement script
- `demo.py` - Early demo script
- `test-system.py` - Ad-hoc system test

**Action:** Move to `archive/scripts/`, remove from Git

### Database Files (Should be gitignored)
- `agentguard.db` - Root database file
- `backend/.env` - Environment file (should never be tracked!)
- `backend/agentguard.db` - Backend database file

**Action:** Remove from Git, add to .gitignore, keep local copies

---

## Files to Keep

### Core Documentation
- `README.md` - Main README (TO BE UPDATED in Section 4)
- `QUICKSTART.md` - Quick start guide
- `TROUBLESHOOTING.md` - Troubleshooting guide
- `docs/ARCHITECTURE.md` - Architecture documentation
- `docs/IMPLEMENTATION_STATUS.md` - Current implementation status
- `docs/LIMITATIONS.md` - Known limitations
- `docs/SCREENSHOT_GUIDE.md` - Screenshot guide

### Official Presentation & Demo
- `Gantry-Goa-Buildathon-2027.pptx` - Final official presentation
- `Gantry-Goa-Buildathon-2027-Template.pptx` - Final template version
- `Gantry-Walkthrough.mp4` - 30-second concept walkthrough
- `Gantry-Sandbox.html` - Interactive concept demonstration

### Current Work Documents
- `GANTRY_CONTEXT.md` - Current context document
- `PRODUCT.md` - Product specification
- `Gantry-Agent-Brief.md` - Current engineering brief (Section 2-8 specs)
- `P0_FIX_REPORT.md` - P0 fix completion report

### Assets
- `assets/` - All Gantry logos and graphics
- `demo_data/` - Sample data for testing

### Code
- `backend/` - Python backend
- `frontend/` - React frontend
- `.gitignore` - Git ignore rules
- `.env.example` - Example environment file

### Batch Scripts
- `start-all.bat` - Convenience startup script
- `start-backend.bat` - Backend startup
- `start-frontend.bat` - Frontend startup
- `run-tests.bat` - Test runner

---

## Files to Update

### .gitignore
Add:
```
*.db
.env
backend/.env
backend/*.db
agentguard.db
```

---

## Actions Taken

1. ✅ Created `archive/` directory structure
2. ⏳ Moved unrelated files to archive/
3. ⏳ Updated .gitignore
4. ⏳ Removed files from Git tracking with `git rm --cached`
5. ⏳ Verified all imports and references still work
6. ⏳ Committed cleanup

---

## Post-Cleanup Structure

```
gantry-goa-buildathon/
├── README.md                           # Main README
├── QUICKSTART.md                       # Quick start guide
├── TROUBLESHOOTING.md                 # Troubleshooting
├── GANTRY_CONTEXT.md                  # Project context
├── PRODUCT.md                         # Product spec
├── Gantry-Agent-Brief.md              # Engineering brief
├── P0_FIX_REPORT.md                   # P0 fix report
├── Gantry-Goa-Buildathon-2027.pptx    # Final presentation
├── Gantry-Walkthrough.mp4             # Demo video
├── Gantry-Sandbox.html                # Concept demo
├── .gitignore                         # Updated
├── .env.example                       # Example env
├── docs/                              # Documentation
│   ├── ARCHITECTURE.md
│   ├── IMPLEMENTATION_STATUS.md
│   ├── LIMITATIONS.md
│   └── SCREENSHOT_GUIDE.md
├── assets/                            # Logos and graphics
│   ├── gantry-logo-*.png
│   └── goa-buildathon-27-template.jpg
├── backend/                           # Python FastAPI backend
│   ├── main.py
│   ├── repair.py
│   ├── models.py
│   ├── database.py
│   ├── worker.py
│   ├── verifiers/
│   ├── requirements.txt
│   └── test_*.py
├── frontend/                          # React TypeScript frontend
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── demo_data/                         # Sample data
│   └── sample_resume.pdf
├── archive/                           # Archived files (not tracked)
│   ├── unrelated-presentations/
│   ├── old-branding/
│   ├── old-docs/
│   └── scripts/
└── start-all.bat                      # Convenience scripts
```

---

## Verification Checklist

- [ ] All imports still work (backend/frontend)
- [ ] README links are valid
- [ ] Asset paths are correct
- [ ] Scripts run without errors
- [ ] No broken documentation references
- [ ] `.gitignore` prevents tracking sensitive files
- [ ] Archive directory contains all moved files

---

## Risk Assessment

**Low Risk:**
- Unrelated presentations (clearly not part of Gantry)
- Old documentation (superseded by current docs)
- Development scripts (preserved in archive)

**Medium Risk:**
- Database files (should never have been tracked, but need to verify backups)

**No Risk:**
- All code remains untouched
- All official assets remain in place
- All current documentation preserved

---

**Cleanup Ready:** YES
**Approval Required:** Files marked for removal are unrelated to Gantry or superseded
