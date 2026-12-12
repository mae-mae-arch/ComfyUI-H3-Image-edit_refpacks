## ✍️ PROMPT RULES — para sa workflow na ito

Isulat sa **English**, **isang aksyon lang** bawat Run. Ang Prompt Enhancer ang magpapahaba, kaya maikli lang dapat.

**FORMAT:** `ACTION + TARGET + with + BAGO. Keep + DAPAT MANATILI. (+ estilo/camera/ilaw)`

| Bahagi | Ano ang ilalagay | Halimbawa |
|---|---|---|
| ACTION | Replace / Add / Remove / Change / Place | Replace |
| TARGET | the bagay + nasaan | the pineapple mascot in `<Picture 1>` |
| BAGO | `<pangalan ng RefPack>` o maikling paglalarawan | `<babe>` |
| KEEP | ang hindi dapat gumalaw | same street, camera angle, lighting |

### 🏷️ Mga tag
- `<Picture 1>` = ang ina-upload mong larawan. Kapag **image = None**, ang unang RefPack na ang Picture 1.
- `<babe>` = pangalan ng RefPack file. Ilagay ang pack sa **👤 Character** slot (folder `characters`) o **🏙 Location** slot (folder `locations`). Kusa itong gagawing *the character shown in `<Picture 2>`, ...*
- Ang RefPack na ginawa mo sa **🧩 Image → RefPack** ay gumagamit ng **pangalang inilagay mo** (`name`), hal. `<my_character_v1>`.
- **Bawal:** `<Subject 1>`, `<Picture 9>` kung wala naman, at maling pangalan. May malinaw na error kapag mali.

### ✅ Mga halimbawa
**A. Upload + RefPack**
`Replace the pineapple mascot in <Picture 1> with <babe>. Keep the same street, camera angle and lighting.`

**B. RefPack lang** (image = None)
`<babe> walking through a neon-lit alley at night, full body, eye-level shot, cinematic lighting.`

**C. Character + Location** (dalawang slot)
`<babe> standing in <hotel>, looking at the camera, natural daylight.`

**D. Alisin ang bagay**
`Remove the white towel from <Picture 1>. Keep everything else the same.`

### 💡 Tips
1. **Huwag ilarawan ang itsura** ng RefPack (buhok, damit). Galing na iyon sa pack.
2. Laging sabihin ang **Keep ...** kapag may ine-edit na larawan.
3. **Para ALISIN ang larawan sa upload box:** sa `image` piliin ang **None**.
4. Kapag None ang image, ang laki ng output ay galing sa `aspect_ratio` at `megapixels` ng Settings.
5. Ang ✨ Prompt Enhancer ay naiintindihan na ang format na ito at ang `<pangalan>` ng RefPack. Para bumalik sa orihinal na enhancer prompt, ipaste ang laman ng `prompts/task_prompt_original.txt` sa task_prompt.
