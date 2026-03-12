# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Kindle to PDF Converter** - A macOS application that converts Kindle books to high-quality PDFs.

**Goal**: Create high-quality PDFs from Kindle books that are readable by NotebookLM and other AI tools.

**Target Platform**: macOS only

**Tech Stack**:
- **Language**: Python 3.10+
- **Kindle Control**: AppleScript (via osascript)
- **Image Capture**: macOS screencapture command
- **PDF Generation**: img2pdf (lossless), PyPDF2 (metadata)
- **End Detection**: MD5 hash comparison

## Architecture

### Hybrid Python + AppleScript Approach

```
User runs: python main.py
    ↓
main.py (Python)
  - Check permissions
  - Verify Kindle is running
  - Pass capture dir path to AppleScript
    ↓
kindle_capture.applescript
  - Get Kindle window position/size
  - Calculate content area (exclude title bar)
  - Capture pages using screencapture -R x,y,w,h
  - Turn pages using key code 49 (Space key)
  - Detect end by MD5 hash comparison
  - Save progress.json
    ↓
pdf_generator.py (Python)
  - Read captured images
  - Convert to PDF using img2pdf (lossless)
  - Add metadata using PyPDF2
```

### Key Files

- **main.py**: CLI entry point, orchestrates the conversion process
- **src/kindle_capture.applescript**: AppleScript that handles Kindle interaction and screen capture
- **src/pdf_generator.py**: PDF generation and metadata utilities

### Important Configuration

All timing and capture parameters are in `src/kindle_capture.applescript`:
- `waitTime: 6.0` - Seconds to wait after page turn (adjust if capturing blank pages)
- `samePageThreshold: 10` - Number of identical pages before stopping (end detection)
- `maxPages: 9999` - Maximum pages (actually stops at end detection)
- Margins: `marginTop: 80`, `marginBottom: 30`, `marginLeft: 20`, `marginRight: 20`

## Common Development Commands

```bash
# Run conversion
python main.py

# Run with options
python main.py --output "MyBook.pdf" --title "Book Title" --author "Author Name"

# Clean up test outputs
rm -rf capture/ output/

# Install dependencies
pip install -r requirements.txt
```

## Critical Implementation Details

### Page Turning Mechanism

The AppleScript uses `key code 49` (Space key) to turn pages. This was determined through testing - other key combinations (Right Arrow, Command+Right Arrow, etc.) did not work with Kindle for Mac.

The script first clicks the Kindle window center to ensure focus:
```applescript
click at {centerX, centerY}
delay 1
```

### End Detection Algorithm

Uses MD5 hash to detect when the book ends:
1. Calculate MD5 hash of each captured image
2. Compare with previous page's hash
3. If same hash appears `samePageThreshold` times consecutively, stop
4. Delete duplicate pages from the end

Example flow:
```
Page 80: hash A (last unique page)
Page 81: hash B (ad or end page)
Page 82: hash B (same)
...
Page 90: hash B (10th consecutive) → Stop
→ Delete pages 81-90
→ PDF contains pages 1-80
```

### Capture Area Calculation

The script calculates the capture area to exclude UI elements:
1. Get window position and size from System Events
2. Subtract margins (especially `marginTop: 80` for title bar)
3. Use `screencapture -R x,y,w,h` for region-specific capture

### Environment Variable Communication

Python passes the capture directory path to AppleScript via `KINDLE_PDF_OUTPUT` environment variable. This allows AppleScript to write to the correct project directory instead of `~/kindle-pdf/`.

## macOS Permissions Required

The app requires two macOS permissions:

1. **Accessibility**: Required for AppleScript to:
   - Check if Kindle process is running
   - Get window position/size
   - Send keystrokes
   - Click windows

2. **Screen Recording**: Required for `screencapture` command

Users must enable these in [System Settings → Privacy & Security] for "Terminal" or "Python".

## Error Handling

The converter handles these scenarios:
- Kindle not running: Shows error with setup instructions
- No accessibility permissions: Shows error with setup guide
- Same page detected: Normal end-of-book detection
- Capture timeout: 2-hour timeout on AppleScript execution

## Known Limitations

1. **macOS only**: Not portable to other platforms
2. **Kindle for Mac required**: Must be logged in
3. **Manual positioning**: User must open book to first page
4. **Speed limited**: 6 seconds per page for reliable capture
5. **No text extraction**: Uses screenshot approach only (no native text layer)

## Testing Changes

When modifying the AppleScript:
1. Test with small page count first (set `maxPages: 5`)
2. Check that pages are actually turning (different MD5 hashes)
3. Verify capture area excludes UI chrome
4. Confirm end detection works reliably

## Output Structure

```
project_root/
├── capture/           # Temporary screenshot storage
│   ├── page_1.png
│   ├── page_2.png
│   └── progress.json  # Capture metadata
├── output/            # Final PDF output
│   └── KindleBook.pdf
└── logs/              # Application logs
    └── kindle2pdf.log
```

## Reference

- [Source article](https://note.com/b_economics/n/n978641fc0abb) - Non-engineer's approach using Mac Shortcuts (this project uses pure AppleScript instead)
