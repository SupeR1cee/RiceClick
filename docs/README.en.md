# RiceClick for Mac

**[Download RiceClick v1.0.0 for macOS](https://github.com/SupeR1cee/RiceClick/releases/download/v1.0.0/RiceClick-1.0.0-macOS-universal.dmg)** · [Release notes and checksums](https://github.com/SupeR1cee/RiceClick/releases/tag/v1.0.0) · [Installation guide in Chinese](https://github.com/SupeR1cee/RiceClick/releases/download/v1.0.0/RiceClick-1.0.0-Install-zh.pdf)

The universal app supports Apple Silicon and Intel on macOS 14 and later. This version is ad-hoc signed and has not been notarized by Apple. macOS may block it on first launch. Verify the source and checksums before opening. Stop if macOS reports damage or malware.

Right-click a batch of photos in Finder, cap the width, compress each file, number the results and create a matching Excel inventory. RiceClick keeps the originals in place and puts each run in a new folder. It is a Finder utility in the RiceBox family.

[简体中文](../README.md) · [User guide](guide-en.md) · [71 local actions](actions.md) · [Build from source](BUILD.md)

<img src="images/general-en.png" width="820" alt="RiceClick General settings with a language switcher and output controls">

## Quick start

Build from source on macOS 14 or later, or install a verified distribution by dragging RiceClick to Applications. Keep a single active copy. Open it once and switch to English in the bottom left. Drop files onto the window, click Choose files, or select files in Finder and look for RiceClick Actions under Services.

Try “Convert to JPG, width 900, compress to 500 KB.” Press Command-Return to review the plan. Common requests match local tools. Edit the steps, change the destination or save a recipe before running. The [examples](../examples/) contain reusable recipes in both languages.

<p>
  <img src="images/command-en.png" width="34%" alt="Describe a task">
  <img src="images/recipe-en.png" width="63%" alt="Recipe editor">
</p>

- Work with images, screenshots, audio, video, PDFs, documents, spreadsheets, folders and archives.
- Use 10 built-in recipes or combine up to 12 actions. Process sequentially or start each action from the originals.
- Inspect audio tracks, prepare contact sheets, transcribe speech offline or redact screenshots. Always check generated text and redactions. Protected music downloads are skipped.
- Optionally connect a local model or your own API. Review the destination and material before sending. Service costs and model availability depend on the provider.
- The universal build targets Apple Silicon and Intel. The app bundles its processing runtime. No separate Python or FFmpeg installation is required. The update repository is empty by default.

[Privacy](../PRIVACY.md) · [Security](../SECURITY.md) · [Release notes](RELEASE.md) · [Third-party notices and media sources](../THIRD_PARTY.md)

RiceClick © 2026 SupeR1cee · [MIT](../LICENSE)
