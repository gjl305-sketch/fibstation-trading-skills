## Voice Delivery Templates for Crypto Alerts

### Hot Signal Template (score ≥50)
**Pattern:** `Crypto alert! [Symbol] moving [X]%, volume [Y]. This is a momentum play.`

### Stop Warning Template
**Pattern:** `Crypto stop alert! [Symbol] at [X]% loss, approaching stop. Position [unprotected|protected].`

### No Hot Signals (score < 50)
- **Skip voice generation** - text-only delivery is correct per specification
- This prevents spam alerts during quiet market periods

## Session Reference
See `references/session-2026-06-22-cycle-quiet.md` for implementation example where no voice was generated during a quiet market cycle.