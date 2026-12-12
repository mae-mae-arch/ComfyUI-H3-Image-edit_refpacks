# H3 Image Studio

MiniMax H3 Image editing in eight nodes (Character x2 + Location RefPack slots, custom-path Save).

| Node | Laman |
| --- | --- |
| 📦 H3 Image Models + LoRA | diffusion model, text encoder, VAE, enhancer model, speed / realism / extra LoRA na may trigger words |
| ⚙️ H3 Image Settings | laki, seed, steps, cfg, sampler, scheduler |
| ✨ H3 Prompt Enhancer | on/off, enhancer model, mga setting, at editable na system / task prompt |
| 🗂 H3 Image RefPacks | hanggang 4 RefPack bilang reference (isulat ang `<pangalan>` sa prompt) |
| 🎨 H3 Image Studio | larawan, prompt, opsyonal na dagdag na reference |
| 💾 H3 Image Save | PNG sa folder na pipiliin mo |

Workflow: `workflows/H3_Image_Edit_Studio_v11.json`

Ang orihinal na utos at template ng prompt enhancer ay nasa `prompts/` (ito ang default ng mga textbox sa Enhancer node). Walang kailangang i-install na dependency.

Kailangan ng ComfyUI na may `MiniMax H3 Image Conditioning` node.

RefPacks: ang larawang nakaimbak sa pack ang ginagamit (hindi ang latent nito, na gawa ng video VAE). Hanapin ang mga pack sa `models/refpacks`.

## Prompt rules
See prompts/prompt_rules.md. image = None removes the uploaded picture (RefPacks only). Unknown <tags> raise a clear error.

Enhancer: prompts/task_prompt.txt understands the prompt format and RefPack groups (original kept in prompts/task_prompt_original.txt). With image = None the Settings aspect ratio is sent to the enhancer.

## Image to RefPack and language
- Image to RefPack node: 1 to 4 photos become a RefPack that is usable in the same run (connect to extra_refpacks). The Save RefPack button saves it into models/refpacks (needs the video VAE and BExplains RefPacks).
- The English / Taglish button at the bottom of the screen switches tooltips, notes, group titles and error messages (texts in web/h3i_texts.json and web/notes).

## Prompt Viewer
The 📝 H3 Image Prompt Viewer node shows the prompt that is really sent to the model (connect Studio final_prompt to it). A long, detailed text means the Prompt Enhancer works; text identical to what you typed means it is OFF.

## Voice in the same RefPack
The Image to RefPack node can add a voice sample (Voice, or a Load Audio node) so the pictures and the voice are saved in one RefPack file. The voice is for the H3 video workflow; this image workflow ignores it.
