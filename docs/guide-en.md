# RiceClick for Mac · 1.1.2

RiceClick is a Finder utility from the RiceBox family. Open the app to see its settings. Switch between English and Simplified Chinese in the bottom left. The language of the macOS Services entry follows the system.

## Your first run

1. Click Choose files or drop a few photos on the window. In Finder, select files and right-click. Look for RiceClick Actions in the context menu or under Services. If it is missing, open the installed app once and return to Finder. The main window and Open With are alternative entry points.
2. Choose Describe a task and type “Convert to JPG, width 900, compress to 500 KB.” Return adds a line. Command-Return continues. Escape cancels.
3. Review compatible files, skipped items, parameters and destination. Image comparisons show a sample of the first previewable step. Use Edit or Change to adjust the plan. Click Run when ready.
4. Click Show files. By default, a new timestamped RiceClick folder appears next to the first original or inside a single selected folder. Check Errors.txt and Skipped.txt for exceptions. If the destination is read-only, choose a different folder. Full Disk Access is unnecessary.

## Make it your own

- Home includes six quick actions, drag and drop, and a language switch. Settings controls the frosted glass, destination, folder label, comparisons and suggestions. Save beside the originals, choose once or ask every time.
- Context Menu lets you find, hide and star individual actions. Only applicable actions appear for a selection.
- Recipes can contain 1–12 local steps. Add a built-in example or build your own. Sequential passes each result to the next step. Put reports or a ZIP last. A final report keeps the preceding files. Independent starts each action from the originals and saves separate results. Review custom parameters before sharing a .riceclick file. Legacy .ricebox files can be imported.
- History remembers up to 40 local runs by default. Select new files to reuse a recipe. Undo checks whether the result still matches the recorded folder before moving it to Trash with confirmation. If a result changed, review it yourself. Clearing history keeps outputs and saved recipes.
- Privacy lets you disable and clear the history or forget reference parameters. References store settings instead of a link to the source.
- About & Updates includes the guides, licenses and uninstall option. Opening the main window checks official GitHub releases by default. When a newer Mac version is available, view its changes and choose View download or Remind me later. You can turn off launch checks or check manually here. If the newest release only contains a Windows package, RiceClick looks for the latest compatible Mac version. No files or keys are sent. Installation is manual.

Closing the settings window keeps the Finder service available. Choose Quit RiceClick or press Command-Q while settings are active to quit. Remove keys and clear history before uninstalling if desired. Removing the app leaves preferences, Keychain entries and results in place.

## Things to try

- Prepare images limits width to 1080, compresses each photo to at most 500 KB, numbers files as Cover_001.jpg and includes an Excel inventory.
- Video delivery inspects streams, exports a frame and creates a contact sheet. With suggestions enabled, Describe a task checks up to eight selected files for missing audio and mixed resolutions. An audio stream can still contain silence. Use the black-frame and silence check and listen before delivery.
- Generate subtitles locally. Transcription produces text and SRT for recordings up to three hours each. Review timing and names. Denoise, normalize loudness and convert to M4A in one recipe. The stereo center/side tool is only an approximation of voice and accompaniment separation.
- Merge PDFs, extract scanned text with OCR, compare documents or combine worksheets. PDF and Word text conversion reflows content. Converting PDF pages to images can remove selectable text and forms and increase size. Excel exports use values and available formula caches, without macros or original layout.
- Choose a folder to sort copies by type, find large files or create an inventory. Duplicate tools produce reports only. Image similarity is approximate.
- Rename by example using a first filename like Trip_007.jpg. Templates accept {name}, {n}, {n:007}, {date} and {shot} for the stem, number, custom start, modification date and capture date respectively. Files without an EXIF date use the modification date.
- Choose Set as reference on a photo, video or audio file, then Match reference on another selection. Images are padded to fit. Audio uses the nearest supported sample rate and bitrate.

## Audio conversion

Use the Audio menu or type “Convert this audio to MP3”. Common conversions run locally and use the first available audio stream. The standard MP3 and M4A actions target 192 kbps. A lossless output cannot restore discarded audio data.

Use ordinary, authorized, decodable files such as MP3, M4A, WAV, FLAC, OGG, WMA and APE. Proprietary downloads such as QQ Music QMC, MFLAC and MGG, Kugou KGM, KGMA, KGG and VPR, or NetEase NCM are identified and skipped. Use the service's authorized playback or an unprotected source you may convert. Changing the extension does not convert a file.

## Optional AI

All 71 local actions work without a model. Common instructions use local matching. Clipboard input is read only when you choose that command. Clipboard screenshots undergo local OCR. For other requests you may choose a model.

1. Under Models & Keys, choose a provider, API protocol, base URL, model or deployment ID and your own key. Replace the workspace and region for Qwen. Azure needs a complete chat endpoint. Remote endpoints require HTTPS. For Ollama and LM Studio, start the local server and use an installed model ID. Local endpoints can use a blank key.
2. Test connection asks before sending a short greeting that may incur costs. Save & use activates the profile. Keys live in the macOS Keychain per provider, protocol and base URL. An empty key field preserves the saved key for that address. Remove a previous key before changing the address if desired. Never paste keys into an endpoint or recipe.
3. Describe a task sends the request, file-type counts and a tool specification after confirmation. The model can only suggest listed actions. Review the plan before running. Ask AI extracts text, OCR or media details locally. Check the displayed destination and material before sending. Follow-ups require confirmation. Naming and grouping create copies only after you review names and pick a folder.
4. Up to 20 documents share approximately 20,000 characters of source text. Follow-ups may include recent exchanges. Long input can be truncated. Review the source and any sensitive data before sending and check the response. Provider fees and retention policies apply.

## Limits

Folder scans skip hidden entries, symbolic links, common application packages and earlier result directories. Select up to 5,000 files. Leave space for temporary output. You can cancel processing. JPG compression may resize pictures and flatten transparency onto white. Static conversion uses the first frame of animated images. Review OCR, table extraction, background removal and automatic redaction. If no sensitive region is detected the redaction action stops without saving an unchecked image.
