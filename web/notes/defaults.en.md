## 📋 DEFAULT SETTINGS

| Setting | Default | Meaning |
|---|---|---|
| aspect_ratio | 16:9 | only used when no image is uploaded |
| megapixels | **4** | 16 = larger but slow, patches were seen in testing |
| seed | randomize | a different result on every Run |
| steps | 6 | 4 while the speed LoRA is ON (automatic) |
| cfg | 1.0 | 🔒 do not change |
| sampler / scheduler | euler / simple | |
| denoise | 1.0 | |

### ✨ Prompt Enhancer
| Setting | Default |
|---|---|
| enhance_prompt | ON (OFF = faster) |
| enhancer_seed | 0 |
| max_length | 8196 |
| thinking | ON |
| temperature / top_k / top_p | 1.0 / 20 / 0.95 |
| system_prompt / task_prompt | original template | ✏️ editable; keep `{input text}` in task_prompt |

### 🧩 Image → RefPack (optional)
- Choose a category, type a name and choose 1 to 4 Photos. It is usable right away in the Run (connect it to `extra_refpacks` of the RefPacks node).
- To save it into `models/refpacks`, press **💾 Save RefPack** (only that node runs). It needs the Video VAE and BExplains RefPacks.
- A normal Run never saves a RefPack (`save_now` is OFF).
- **Voice:** add a voice sample (or connect Load Audio) to store the voice in the **same** RefPack as the pictures. It is meant for the H3 video workflow; this image workflow ignores the voice, but the pack still works. It needs the audio VAE.

### 🗂 RefPacks
- Slots: 👤 Character 1, 👤 Character 2, 🏙 Location. Each slot only lists packs from the right folder (`characters` or `locations`).
- Write `<pack_name>` in the prompt, e.g. `<babe> standing in <hotel>`. It automatically becomes `<Picture N>`.
- An uploaded image is `<Picture 1>`; the RefPacks follow it.
- image = **None** = only the RefPacks are used. Read ✍️ Prompt Rules next to the Studio node.

### LoRA
| LoRA | Default | Strength |
|---|---|---|
| ⚡ speed | OFF | 1.0 |
| 🧑 realism | ON (`r34l1sm`) | 1.0 |
| ➕ extra | OFF | 1.0 |

### Save
- **folder:** `H3_Image_Edit` (inside the ComfyUI output folder). For your own folder, type the full path, e.g. `D:\MyPictures\H3`. The folder is created if missing.
- **filename:** `h3_edit` (no extension). `{date}` and `{time}` work, e.g. `babe_{date}`.
- **format:** png (includes the workflow) / jpg / webp. **quality** 95 for jpg and webp.
- **if_exists:** `add number` = never overwrites (`_2`, `_3`); `overwrite` = replaces the old file.

### 🌐 Language
The button at the bottom of the screen switches between **English** and **Taglish** for tooltips, notes, STEP titles and error messages.

### ⏱ Speed on RTX 5080 Laptop (4 MP)
- Enhancer ON: about 3 to 3.5 minutes
- Enhancer OFF + speed ON: about 2 minutes
- 16 MP, enhancer ON: about 6 minutes
