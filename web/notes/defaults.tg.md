## 📋 DEFAULT SETTINGS

| Setting | Default | Paliwanag |
|---|---|---|
| aspect_ratio | 16:9 | para lang kapag walang ina-upload na larawan |
| megapixels | **4** | 16 = mas malaki pero mabagal, may nakitang patch sa test |
| seed | randomize | iba ang resulta kada Run |
| steps | 6 | 4 kapag ON ang speed LoRA (kusa) |
| cfg | 1.0 | 🔒 huwag galawin |
| sampler / scheduler | euler / simple | |
| denoise | 1.0 | |

### ✨ Prompt Enhancer
| Setting | Default |
|---|---|
| enhance_prompt | ON (OFF = mas mabilis) |
| enhancer_seed | 0 |
| max_length | 8196 |
| thinking | ON |
| temperature / top_k / top_p | 1.0 / 20 / 0.95 |
| system_prompt / task_prompt | orihinal ng template | ✏️ puwedeng i-edit; panatilihin ang `{input text}` sa task_prompt |

### 🧩 Image → RefPack (opsyonal)
- Pumili ng category, ilagay ang pangalan, at pumili ng 1 hanggang 4 na Photo. Magagamit agad ito sa Run (ikabit sa `extra_refpacks` ng RefPacks node).
- Para i-save sa `models/refpacks`: pindutin ang **💾 I-save ang RefPack** (ang node na iyon lang ang tatakbo). Kailangan ang Video VAE at ang BExplains RefPacks.
- Hindi nase-save ang RefPack sa normal na Run (`save_now` ay OFF).
- **Voice:** maglagay ng sample ng boses (o ikabit ang Load Audio) para isama ang boses sa **iisang** RefPack kasama ng mga larawan. Para ito sa H3 video workflow; hindi ginagamit ng image workflow na ito ang boses, pero gumagana pa rin ang pack. Kailangan ang audio VAE.

### 🗂 RefPacks
- Slots: 👤 Character 1, 👤 Character 2, 🏙 Location. Bawat slot ay nagpapakita lang ng pack sa tamang folder (`characters` o `locations`).
- Isulat sa prompt ang `<pangalan_ng_pack>`, hal. `<babe> standing in <hotel>`. Awtomatiko itong gagawing `<Picture N>`.
- May upload na larawan = `<Picture 1>`; ang mga RefPack ang kasunod.
- image = **None** = RefPacks lang ang gagamitin. Basahin ang ✍️ Prompt Rules sa tabi ng Studio node.

### LoRA
| LoRA | Default | Lakas |
|---|---|---|
| ⚡ speed | OFF | 1.0 |
| 🧑 realism | ON (`r34l1sm`) | 1.0 |
| ➕ extra | OFF | 1.0 |

### Save
- **folder:** `H3_Image_Edit` (sa loob ng ComfyUI output). Para sa sarili mong folder, ilagay ang buong path, hal. `D:\MyPictures\H3`. Ginagawa ang folder kung wala pa.
- **filename:** `h3_edit` (walang extension). Puwede ang `{date}` at `{time}`, hal. `babe_{date}`.
- **format:** png (may kasamang workflow) / jpg / webp. **quality** 95 para sa jpg at webp.
- **if_exists:** `add number` = hindi nagpapatong (`_2`, `_3`); `overwrite` = pinapalitan ang luma.

### 🌐 Wika
Ang button sa ibaba ng screen ay nagpapalit ng **English** at **Taglish** para sa tooltips, notes, pamagat ng STEP at mga error message.

### ⏱ Bilis sa RTX 5080 Laptop (4 MP)
- Enhancer ON: mga 3 hanggang 3.5 minuto
- Enhancer OFF + speed ON: mga 2 minuto
- 16 MP, enhancer ON: mga 6 minuto
