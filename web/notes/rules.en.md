## ✍️ PROMPT RULES — for this workflow

Write in **English**, **one action only** per Run. The Prompt Enhancer makes it longer, so keep it short.

**FORMAT:** `ACTION + TARGET + with + NEW CONTENT. Keep + WHAT MUST STAY. (+ style/camera/light)`

| Part | What to write | Example |
|---|---|---|
| ACTION | Replace / Add / Remove / Change / Place | Replace |
| TARGET | the thing + where it is | the pineapple mascot in `<Picture 1>` |
| NEW CONTENT | `<RefPack name>` or a short description | `<babe>` |
| KEEP | what must not move | same street, camera angle, lighting |

### 🏷️ Tags
- `<Picture 1>` = the image you upload. When **image = None**, the first RefPack is Picture 1.
- `<babe>` = the RefPack file name. Put the pack in a **👤 Character** slot (folder `characters`) or the **🏙 Location** slot (folder `locations`). It automatically becomes *the character shown in `<Picture 2>`, ...*
- A RefPack made with **🧩 Image → RefPack** uses the **name you typed** (`name`), e.g. `<my_character_v1>`.
- **Not allowed:** `<Subject 1>`, a `<Picture 9>` that does not exist, and wrong names. A clear error appears when something is wrong.

### ✅ Examples
**A. Upload + RefPack**
`Replace the pineapple mascot in <Picture 1> with <babe>. Keep the same street, camera angle and lighting.`

**B. RefPack only** (image = None)
`<babe> walking through a neon-lit alley at night, full body, eye-level shot, cinematic lighting.`

**C. Character + Location** (two slots)
`<babe> standing in <hotel>, looking at the camera, natural daylight.`

**D. Remove an object**
`Remove the white towel from <Picture 1>. Keep everything else the same.`

### 💡 Tips
1. **Do not describe the look** of a RefPack (hair, clothes). It already comes from the pack.
2. Always say **Keep ...** when you edit an image.
3. **To REMOVE the image from the upload box:** choose **None** in `image`.
4. With image = None, the output size comes from `aspect_ratio` and `megapixels` in Settings.
5. The ✨ Prompt Enhancer already understands this format and RefPack `<name>` tags. To go back to the original enhancer prompt, paste the contents of `prompts/task_prompt_original.txt` into task_prompt.
