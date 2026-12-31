# RiceClick for Windows and Mac

Select files in Explorer or Finder and open RiceClick from the context menu. A single recipe can resize and compress a set of images, number the results and create a matching Excel inventory. Each run saves to a new folder and keeps the originals in place.

**[Windows x64 ZIP](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.2/RiceClick-1.1.2-Windows-x64.zip)** · **[Universal Mac DMG](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.2/RiceClick-1.1.2-macOS-universal.dmg)** · [v1.1.2 release](https://github.com/SupeR1cee/RiceClick/releases/tag/v1.1.2) · [Checksums](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.2/SHA256SUMS) · [简体中文](../README.md)

## First launch

- **Windows 10 22H2 or 11, x64**. Extract the entire ZIP to a permanent folder on a local drive. Open RiceClick.exe and choose Explorer menu → Enable menu. Right-click a file and choose RiceClick. On Windows 11, try Show more options. For a batch, use Send to → RiceClick or drop files on the window. Remove the menu before moving or deleting the folder. [Windows guide](../windows/README.md)
- **macOS 14+, Apple Silicon and Intel**. Open the DMG, drag RiceClick to Applications and launch it once. Right-click selected files in Finder and look for RiceClick Actions under Services. [Mac guide](guide-en.md)
- The Windows package is unsigned. The Mac build is ad-hoc signed and has not been notarized by Apple. Check the source and file hashes first. Keep system protections enabled. Stop if the download is damaged, flagged as malware or fails verification.

<img src="images/general-en.png" width="820" alt="Mac workbench and language control">

## Try it

Switch language in the bottom left, drag in a picture and choose **Describe a task**. Try “Convert to JPG, width 900, compress to 500 KB.” Press Ctrl+Enter on Windows or Command+Return on Mac. Check the plan and output folder before running.

- [71 local actions](actions.md) include image conversion, offline transcription, OCR, PDF processing, audio and video checks, batch naming and filing. Python and FFmpeg are bundled.
- Start with [10 examples](../examples/) or combine up to 12 steps. Apply steps to previous results or use the original inputs independently.
- On launch, Home looks for a compatible release on GitHub. A version exclusive to another platform is skipped. A newer compatible version shows changes and a download link. You can defer it or turn off launch checks under About & Updates. The app never installs updates itself.
- Optional AI uses your selected model or local endpoint. Review the destination, material and possible costs before sending. Verify redactions, OCR and transcripts by hand. Protected music formats are skipped.

[Build](BUILD.md) · [Privacy](../PRIVACY.md) · [Security](../SECURITY.md) · [Changes](../CHANGELOG.md) · [Mac notices](../THIRD_PARTY.md) · [Windows notices](../windows/THIRD_PARTY.md)

RiceClick © 2026 SupeR1cee · [MIT](../LICENSE)
