"""MiniMax H3 Image editing: Models + LoRA, Settings, Prompt Enhancer, Studio (image + prompt) and Save.

Studio expands into the core nodes of the official image-edit template, so
caching, previews and progress work as they do in the original graph.
"""
import json
import os
import re
import time
from pathlib import Path

import comfy.samplers
import comfy.utils
import folder_paths
import nodes
import numpy as np
import torch
from comfy.cli_args import args
from comfy_api.latest import ComfyExtension, io, ui
from comfy_extras.nodes_audio import load as load_audio
from comfy_execution.graph_utils import GraphBuilder
from aiohttp import web
from PIL import Image, ImageOps
from PIL.PngImagePlugin import PngInfo
from safetensors import safe_open
from server import PromptServer

CATEGORY = "H3 Image Studio"
Models = io.Custom("H3I_MODELS")
Settings = io.Custom("H3I_SETTINGS")
Enhancer = io.Custom("H3I_ENHANCER")
RefPacks = io.Custom("H3I_REFPACKS")
REFPACK_FOLDERS = ("refpacks", "bexplains_refpacks")
REFPACK_META = "bexplains_refpack"
REFPACK_SLOTS = [("character_1", "characters", "👤 Character 1"), ("character_2", "characters", "👤 Character 2"), ("location_1", "locations", "🏙 Location")]
REFPACK_CATEGORIES = {"character": "characters", "item": "items", "outfit": "outfits", "location": "locations", "style": "styles"}
IMAGE_FORMATS = {"png": ".png", "jpg": ".jpg", "webp": ".webp"}
NO_IMAGE = "None"
ASPECT_RATIOS = ["1:1 (Square)", "2:3 (Portrait Photo)", "3:2 (Photo)", "3:4 (Portrait Standard)", "4:3 (Standard)", "9:16 (Portrait Widescreen)", "16:9 (Widescreen)", "21:9 (Ultrawide)"]
NO_LORA = "None"
PROMPTS = Path(__file__).parent / "prompts"
LANG = {"value": "tg"}


def _t(taglish, english):
    """Error text in the language chosen with the toggle button in the browser."""
    return english if LANG["value"] == "en" else taglish


@PromptServer.instance.routes.post("/h3i/lang")
async def _set_lang(request):
    LANG["value"] = "en" if (await request.json()).get("lang") == "en" else "tg"
    return web.json_response({"lang": LANG["value"]})


def _model_input(name, folder, default, tooltip):
    files = folder_paths.get_filename_list(folder)
    found = next((f for f in files if os.path.basename(f) == default), None)
    return io.Combo.Input(name, options=files, default=found, tooltip=tooltip)


def _refpack_files(category):
    files = []
    for folder in REFPACK_FOLDERS:
        if folder in folder_paths.folder_names_and_paths:
            files += [f for f in folder_paths.get_filename_list(folder) if f not in files and Path(f).parts[0] == category and not f.endswith(".references.safetensors")]
    return files


def _refpack_path(name):
    for folder in REFPACK_FOLDERS:
        if folder in folder_paths.folder_names_and_paths and (path := folder_paths.get_full_path(folder, name)):
            return path
    raise ValueError(_t(f"Hindi makita ang RefPack na {name}.", f"RefPack not found: {name}."))


def _load_refpack_images(path):
    """The reference pixels stored in a RefPack. Its latents come from the video VAE, so they are not used."""
    with safe_open(path, framework="pt", device="cpu") as f:
        manifest = json.loads((f.metadata() or {}).get(REFPACK_META) or "{}")
        entries = [e for e in manifest.get("entries", []) if e.get("kind") == "image" and "vision_key" in e]
        if not entries:
            raise ValueError(_t(f"Walang larawan ang RefPack na {os.path.basename(path)}. Mga RefPack na may larawan lang (character, item, outfit, location, style) ang puwede.",
                                f"RefPack {os.path.basename(path)} has no pictures. Only picture RefPacks (character, item, outfit, location, style) work here."))
        return [f.get_tensor(e["vision_key"]).float() for e in entries]


def _lora_inputs(kind, label, default, on, trigger):
    files = folder_paths.get_filename_list("loras")
    found = next((f for f in files if os.path.basename(f) == default), NO_LORA)
    return [
        io.Boolean.Input(f"{kind}_lora_on", default=on and found != NO_LORA, tooltip=f"ON/OFF ng {label} LoRA."),
        io.Combo.Input(f"{kind}_lora", options=[NO_LORA] + files, default=found, tooltip=f"File ng {label} LoRA (models/loras). None = walang LoRA."),
        io.Float.Input(f"{kind}_lora_strength", default=1.0, min=-10.0, max=10.0, step=0.05, tooltip="Lakas ng LoRA. 1.0 = buo, 0.6-0.8 = mas banayad."),
        io.String.Input(f"{kind}_lora_trigger", default=trigger, tooltip="Trigger words ng LoRA. Awtomatikong idinadagdag sa unahan ng prompt kapag ON ang LoRA. Puwedeng blangko."),
    ]


class H3ImageModels(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3ImageModels",
            display_name="📦 H3 Image Models + LoRA",
            description="Dito pinipili ang lahat ng model file at LoRA. Minsanang setup lang.",
            category=CATEGORY,
            inputs=[
                _model_input("diffusion_model", "diffusion_models", "minimax_h3_image_pruned_int8_convrot.safetensors", "MiniMax H3 Image model (models/diffusion_models)."),
                _model_input("text_encoder", "text_encoders", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "Qwen3-VL 32B text encoder (models/text_encoders)."),
                _model_input("vae", "vae", "minimax_h3_image_vae_fp16.safetensors", "MiniMax H3 IMAGE VAE, hindi ang video VAE (models/vae)."),
                *_lora_inputs("speed", "pampabilis (turbo)", "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", False, ""),
                io.Int.Input("speed_lora_steps", default=4, min=1, max=100, tooltip="Steps na gagamitin kapag ON ang speed LoRA (pinapalitan ang steps sa Settings)."),
                *_lora_inputs("realism", "pang-realism ng tao", "h3-realism-people-t2v-i2v-r2v.safetensors", True, "r34l1sm"),
                *_lora_inputs("extra", "dagdag", NO_LORA, False, ""),
            ],
            outputs=[Models.Output(display_name="models", tooltip="Ikabit sa models ng Studio node.")],
        )

    @classmethod
    def execute(cls, diffusion_model, text_encoder, vae, speed_lora_steps, **loras):
        active = [k for k in ("speed", "realism", "extra") if loras[f"{k}_lora_on"] and loras[f"{k}_lora"] != NO_LORA]
        return io.NodeOutput({
            "diffusion_model": diffusion_model, "text_encoder": text_encoder, "vae": vae,
            "loras": [(loras[f"{k}_lora"], loras[f"{k}_lora_strength"]) for k in active],
            "triggers": ", ".join(t for k in active if (t := loras[f"{k}_lora_trigger"].strip())),
            "speed_steps": speed_lora_steps if "speed" in active else None,
        })


class H3ImageRefPacks(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3ImageRefPacks",
            display_name="🗂 H3 Image RefPacks",
            description="Pumili ng Character (hanggang 2) at Location (1) na RefPack bilang reference ng larawan. Isulat ang <pangalan> ng pack sa prompt, hal. <babe> standing in <hotel>.",
            category=CATEGORY,
            inputs=[io.Combo.Input(slot, options=["None"] + _refpack_files(category), default="None", display_name=label,
                                   tooltip=f"RefPack mula sa models/refpacks/{category}. Ang pangalan ng file (hal. {example}) ang isusulat sa prompt bilang <{example}>. Kung wala, piliin ang None.") for slot, category, label in REFPACK_SLOTS for example in ["babe" if category == "characters" else "hotel"]]
            + [RefPacks.Input("extra_refpacks", optional=True, tooltip="Opsyonal: ikabit ang output ng 🧩 H3 Image → RefPack para magamit agad ang bagong larawan. Susunod siya sa mga napili sa itaas.")],
            outputs=[RefPacks.Output(display_name="refpacks", tooltip="Ikabit sa refpacks ng Studio node.")],
        )

    @classmethod
    def fingerprint_inputs(cls, character_1, character_2, location_1, **kwargs):
        return [os.path.getmtime(_refpack_path(name)) for name in (character_1, character_2, location_1) if name != "None"]

    @classmethod
    def execute(cls, extra_refpacks=None, **packs):
        chosen = {name: slot.split("_")[0] for slot, name in packs.items() if name != "None"}
        return io.NodeOutput([{"alias": Path(name).stem, "role": role, "images": _load_refpack_images(_refpack_path(name))} for name, role in chosen.items()] + (extra_refpacks or []))


def _load_photo(name):
    image = ImageOps.exif_transpose(Image.open(folder_paths.get_annotated_filepath(name))).convert("RGB")
    return torch.from_numpy(np.asarray(image).astype("float32") / 255.0)[None]


def _shrink(image, megapixels):
    height, width = image.shape[1:3]
    scale = min(1.0, (megapixels * 1024 * 1024 / (width * height)) ** 0.5)
    new_width, new_height = max(32, round(width * scale / 32) * 32), max(32, round(height * scale / 32) * 32)
    if (new_width, new_height) == (width, height):
        return image
    return comfy.utils.common_upscale(image.movedim(-1, 1), new_width, new_height, "area", "disabled").movedim(1, -1)


class H3ImageMakeRefPack(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        photos = [NO_IMAGE] + sorted(nodes.LoadImage.INPUT_TYPES()["required"]["image"][0])
        voices = [NO_IMAGE] + sorted(folder_paths.filter_files_content_types(os.listdir(folder_paths.get_input_directory()), ["audio", "video"]))
        return io.Schema(
            node_id="H3ImageMakeRefPack",
            display_name="🧩 H3 Image → RefPack",
            description="Gawing RefPack ang 1 hanggang 4 na larawan, at puwedeng dagdagan ng boses (voice) sa iisang file. Magagamit agad sa workflow na ito, at puwede ring i-save sa models/refpacks para sa susunod.",
            category=CATEGORY,
            is_output_node=True,
            inputs=[
                io.Combo.Input("category", options=list(REFPACK_CATEGORIES), default="character", tooltip="Anong klase ng RefPack. Dito rin mase-save: models/refpacks/<folder>."),
                io.String.Input("name", default="my_character_v1", tooltip="Pangalan ng RefPack. Ito ang isusulat sa prompt bilang <pangalan>. Walang / \\ : * ? \" < > |."),
                *[io.Combo.Input(f"photo_{i}", options=photos, default=NO_IMAGE, upload=io.UploadType.image, display_name=f"Photo {i}",
                                 tooltip="Larawan para sa RefPack. Para ALISIN, piliin ang None. Mas maganda kung magkakaibang anggulo ng iisang tao o lugar (harap, gilid, likod).") for i in range(1, 5)],
                io.Image.Input("images", optional=True, tooltip="Opsyonal: ikabit ang larawan galing sa ibang node. Idadagdag pagkatapos ng mga photo sa itaas."),
                io.Combo.Input("voice", options=voices, default=NO_IMAGE, upload=io.UploadType.audio, display_name="Voice",
                               tooltip="Opsyonal: sample ng boses ng tauhan. Isasama sa iisang RefPack kasama ng mga larawan, para magkasama ang mukha at boses. Ginagamit lang ito ng H3 video workflow; hindi ito ginagamit ng image workflow na ito. Para ALISIN, piliin ang None."),
                io.Audio.Input("audio", optional=True, tooltip="Opsyonal: ikabit ang boses galing sa Load Audio node. Mas mataas ang prayoridad nito kaysa sa Voice sa itaas."),
                io.Float.Input("reference_megapixels", default=0.3, min=0.01, max=8.0, step=0.05, tooltip="Laki ng bawat larawan sa RefPack (megapixels). 0.3 = rekomendado ng H3. Taasan para sa mas pinong mukha o damit, pero mas mabigat."),
                io.Boolean.Input("overwrite", default=False, tooltip="OFF: hindi papayag kung may RefPack nang ganoong pangalan. ON: papalitan ang luma."),
                _model_input("video_vae_name", "vae", "minimax_h3_video_vae_int8_convrot.safetensors", "Video VAE na gagamitin sa pag-save ng RefPack. Hindi ito ni-lo-load kapag hindi nagse-save."),
                _model_input("audio_vae_name", "vae", "minimax_h3_audio_vae_fp32.safetensors", "Audio VAE para sa boses. Ginagamit lang kapag may Voice at nagse-save."),
                io.Boolean.Input("save_now", default=False, tooltip="Kapag OFF, walang ise-save at walang bagal sa normal na Run. Pindutin ang 💾 Save RefPack button; ino-on nito ito sandali at ang node na ito lang ang tatakbo."),
            ],
            outputs=[RefPacks.Output(display_name="refpacks", tooltip="Ikabit sa extra_refpacks ng 🗂 H3 Image RefPacks node para magamit agad.")],
        )

    @classmethod
    def validate_inputs(cls, **inputs):
        for key, value in inputs.items():
            if key in ("voice", *(f"photo_{i}" for i in range(1, 5))) and value != NO_IMAGE and not folder_paths.exists_annotated_filepath(value):
                return f"Invalid file: {value}"
        return True

    @classmethod
    def fingerprint_inputs(cls, save_now, **kwargs):
        return float("nan") if save_now else "idle"

    @classmethod
    def execute(cls, category, name, voice, reference_megapixels, overwrite, video_vae_name, audio_vae_name, save_now, images=None, audio=None, **photos):
        frames = [_load_photo(photo) for photo in photos.values() if photo != NO_IMAGE]
        if audio is None and voice != NO_IMAGE:
            waveform, sample_rate = load_audio(folder_paths.get_annotated_filepath(voice))
            audio = {"waveform": waveform.unsqueeze(0), "sample_rate": sample_rate}
        if images is not None:
            frames += [images[i:i + 1] for i in range(images.shape[0])]
        name = name.strip()
        output = {}
        if save_now:
            if not frames and audio is None:
                raise ValueError(_t("Walang larawan at walang boses. Pumili ng kahit isang Photo o Voice.", "No pictures and no voice. Choose at least one Photo or a Voice."))
            if not name or re.search(r'[/\\:*?"<>|]', name):
                raise ValueError(_t("Maglagay ng malinis na pangalan (walang / \\ : * ? \" < > |).", "Enter a clean name (no / \\ : * ? \" < > |)."))
            encode, encode_audio, save = (nodes.NODE_CLASS_MAPPINGS.get(key) for key in ("BExplainsH3EncodeImages", "BExplainsH3EncodeAudio", "BExplainsSaveRefPack"))
            if encode is None or encode_audio is None or save is None:
                raise RuntimeError(_t("Kailangan ang BExplains_RefPacks at BExplains_H3_RefPacks para mag-save ng RefPack. I-install ang mga iyon at i-restart ang ComfyUI.",
                                      "Saving a RefPack needs BExplains_RefPacks and BExplains_H3_RefPacks. Install them and restart ComfyUI."))
            pack = None
            if frames:
                vae = nodes.VAELoader().load_vae(video_vae_name)[0]
                pack = encode().encode(vae, frames[0], name, reference_megapixels=reference_megapixels, **{f"image_{i}": frame for i, frame in enumerate(frames[1:], 2)})[0]
            if audio is not None:
                voice_pack = encode_audio().encode(nodes.VAELoader().load_vae(audio_vae_name)[0], audio, name)[0]
                # one file holds both: the pictures and the voice, so the same pack gives the same face and voice
                pack = voice_pack if pack is None else {**pack, "target": "h3_video", "source_target": "h3_video", "entries": pack["entries"] + voice_pack["entries"]}
            output["ui"] = ui.PreviewText(save().save(pack, f"{REFPACK_CATEGORIES[category]}/{name}.safetensors", overwrite)["ui"]["text"][0])
        packs = [{"alias": name or category, "role": category, "images": [_shrink(frame, reference_megapixels) for frame in frames]}] if frames else []
        return io.NodeOutput(packs, **output)


class H3ImageSettings(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3ImageSettings",
            display_name="⚙️ H3 Image Settings",
            description="Lahat ng setting ng pag-generate. Nasa note na DEFAULT SETTINGS ang mga panimulang value.",
            category=CATEGORY,
            inputs=[
                io.Float.Input("megapixels", default=4.0, min=0.5, max=24.0, step=0.5, tooltip="Laki ng output (megapixels). 4 = rekomendado. 16 = native at mas malaki, pero mas mabagal at puwedeng may lumabas na parisukat na patch."),
                io.Combo.Input("aspect_ratio", options=ASPECT_RATIOS, default="16:9 (Widescreen)", tooltip="Hugis ng output kapag walang ina-upload na larawan (RefPacks lang). Kapag may larawan, sinusunod ang hugis nito."),
                io.Int.Input("seed", default=0, min=0, max=0xffffffffffffffff, control_after_generate=True, tooltip="Parehong seed + parehong settings = parehong resulta."),
                io.Int.Input("steps", default=6, min=1, max=100, tooltip="6 ang default ng model na ito. Hindi ginagamit kapag ON ang speed LoRA."),
                io.Float.Input("cfg", default=1.0, min=0.0, max=30.0, step=0.1, tooltip="Iwan sa 1.0."),
                io.Combo.Input("sampler", options=comfy.samplers.KSampler.SAMPLERS, default="euler", tooltip="Default: euler."),
                io.Combo.Input("scheduler", options=comfy.samplers.KSampler.SCHEDULERS, default="simple", tooltip="Default: simple."),
                io.Float.Input("denoise", default=1.0, min=0.0, max=1.0, step=0.01, tooltip="Iwan sa 1.0."),
            ],
            outputs=[Settings.Output(display_name="settings", tooltip="Ikabit sa settings ng Studio node.")],
        )

    @classmethod
    def execute(cls, **settings):
        return io.NodeOutput(settings)


class H3ImagePromptEnhancer(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3ImagePromptEnhancer",
            display_name="✨ H3 Prompt Enhancer",
            description="Pinapahaba at pinagaganda ng AI ang maikling prompt mo bago mag-generate. I-OFF ang enhance_prompt para gamitin ang prompt mo nang eksakto (mas mabilis).",
            category=CATEGORY,
            inputs=[
                io.Boolean.Input("enhance_prompt", default=True, tooltip="ON: pahahabain at pagagandahin ng AI ang prompt mo. OFF: gagamitin ang prompt mo nang eksakto at mas mabilis."),
                _model_input("enhancer_model", "text_encoders", "qwen3.5_9b_w4a8_gptq.safetensors", "Qwen3.5 9B na nagpapahaba ng prompt (models/text_encoders). Ginagamit lang kapag ON ang enhance_prompt."),
                io.Int.Input("enhancer_seed", default=0, min=0, max=0xffffffffffffffff, tooltip="Palitan para makakuha ng ibang bersyon ng pinahabang prompt."),
                io.Int.Input("max_length", default=8196, min=1, max=32768, advanced=True, tooltip="Pinakamahabang sagot ng enhancer."),
                io.Boolean.Input("thinking", default=True, advanced=True, tooltip="Pag-iisipin muna ang enhancer bago sumagot."),
                io.Float.Input("temperature", default=1.0, min=0.01, max=2.0, step=0.01, advanced=True, tooltip="Pagka-malikhain ng enhancer."),
                io.Int.Input("top_k", default=20, min=0, max=1000, advanced=True, tooltip="Sampling ng enhancer."),
                io.Float.Input("top_p", default=0.95, min=0.0, max=1.0, step=0.01, advanced=True, tooltip="Sampling ng enhancer."),
                io.String.Input("system_prompt", multiline=True, default=(PROMPTS / "system_prompt.txt").read_text(encoding="utf-8"),
                                tooltip="Pangunahing utos sa enhancer: paano siya sasagot. I-edit kung gusto mong baguhin ang format ng sagot. Dapat JSON pa rin ang sagot na may expanded_caption, kung hindi ay walang makukuhang prompt."),
                io.String.Input("task_prompt", multiline=True, default=(PROMPTS / "task_prompt.txt").read_text(encoding="utf-8"),
                                tooltip="Template ng gawain at istilo ng enhancer. Dapat may {input text} dito: doon ilalagay ang prompt mo. Puwede kang magdagdag ng sariling patakaran, hal. 'Always keep the camera angle'."),
            ],
            outputs=[Enhancer.Output(display_name="enhancer", tooltip="Ikabit sa enhancer ng Studio node.")],
        )

    @classmethod
    def execute(cls, **enhancer):
        return io.NodeOutput(enhancer)


class H3ImageStudio(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3ImageStudio",
            display_name="🎨 H3 Image Studio",
            description="Ilagay ang larawan at prompt dito, tapos pindutin ang Run.",
            category=CATEGORY,
            enable_expand=True,
            inputs=[
                Models.Input("models", tooltip="Mula sa Models + LoRA node."),
                Settings.Input("settings", tooltip="Mula sa Settings node."),
                Enhancer.Input("enhancer", tooltip="Mula sa Prompt Enhancer node."),
                io.Combo.Input("image", options=[NO_IMAGE] + sorted(nodes.LoadImage.INPUT_TYPES()["required"]["image"][0]), default=NO_IMAGE, upload=io.UploadType.image,
                               tooltip="Ang larawang ie-edit (<Picture 1>). Para ALISIN ang larawan, piliin ang None sa listahan. Kapag None, RefPacks lang ang gagamitin at ang laki ay galing sa aspect_ratio at megapixels ng Settings."),
                io.String.Input("prompt", multiline=True, tooltip="Ano ang gagawin? Hal: Replace the taxi in <Picture 1> with a pink ice-cream truck. Puwede ring isulat ang <pangalan_ng_refpack>, hal. <mara> standing in <hotel>."),
                RefPacks.Input("refpacks", optional=True, tooltip="Opsyonal: mula sa RefPacks node. Susunod sila sa larawan mo (<Picture 2>, <Picture 3>...)."),
                io.Autogrow.Input("references", optional=True, template=io.Autogrow.TemplateNames(
                    io.Image.Input("reference"), names=[f"picture_{i}" for i in range(2, 11)], min=0),
                    tooltip="Opsyonal: dagdag na reference. picture_2 = <Picture 2> sa prompt."),
            ],
            outputs=[
                io.Image.Output(display_name="result", tooltip="Ang na-edit na larawan."),
                io.Image.Output(display_name="original", tooltip="Ang input na larawan, na-resize sa laki ng output."),
                io.String.Output(display_name="final_prompt", tooltip="Ang prompt na talagang ginamit (pinahaba at may trigger words)."),
            ],
        )

    @classmethod
    def fingerprint_inputs(cls, image, **kwargs):
        return nodes.LoadImage.IS_CHANGED(image) if image != NO_IMAGE else ""

    @classmethod
    def validate_inputs(cls, image):
        return nodes.LoadImage.VALIDATE_INPUTS(image) if image != NO_IMAGE else True

    @classmethod
    def execute(cls, models, settings, enhancer, image, prompt, refpacks=None, references=None):
        g = GraphBuilder()
        pictures, aliases = [], {}
        if image != NO_IMAGE:
            loaded = g.node("LoadImage", image=image)
            scaled = g.node("ResizeImageMaskNode", input=loaded.out(0), scale_method="area",
                            **{"resize_type": "scale total pixels", "resize_type.megapixels": settings["megapixels"]})
            pictures.append(g.node("ResizeImageMaskNode", input=scaled.out(0), scale_method="area",
                                   **{"resize_type": "scale to multiple", "resize_type.multiple": 32}).out(0))
            size = g.node("GetImageSize", image=pictures[0])
        else:
            size = g.node("ResolutionSelector", aspect_ratio=settings["aspect_ratio"], megapixels=settings["megapixels"], multiple=32)
        for pack in refpacks or []:
            first = len(pictures) + 1
            pictures += pack["images"]
            tags = [f"<Picture {i}>" for i in range(first, len(pictures) + 1)]
            aliases[pack["alias"].casefold()] = f"the {pack['role']} shown in " + (tags[0] if len(tags) == 1 else ", ".join(tags[:-1]) + " and " + tags[-1])
        pictures += [references[k] for k in sorted(references or {}, key=lambda k: int(k.rsplit("_", 1)[-1])) if references[k] is not None]
        if not pictures:
            raise ValueError(_t("Maglagay ng larawan (hindi None) o kahit isang RefPack.", "Choose an image (not None) or at least one RefPack."))
        prompt = re.sub(r"<([^<>\n]+)>", lambda m: aliases.get(m.group(1).strip().casefold(), m.group(0)), prompt)
        for tag in re.findall(r"<([^<>\n]+)>", prompt):
            number = re.fullmatch(r"Picture (\d+)", tag)
            if not number or not 1 <= int(number.group(1)) <= len(pictures):
                known = ", ".join("<" + a + ">" for a in aliases)
                raise ValueError(_t(f"Hindi kilala ang <{tag}> sa prompt. Puwede lang: <Picture 1> hanggang <Picture {len(pictures)}> o ang pangalan ng RefPack na napili sa slot ({known or 'walang RefPack'}). Kung <{tag}> ay RefPack, piliin ito sa Character o Location slot ng RefPacks node.",
                                    f"Unknown <{tag}> in the prompt. Only <Picture 1> to <Picture {len(pictures)}> or a RefPack name selected in a slot ({known or 'no RefPack selected'}). If <{tag}> is a RefPack, select it in a Character or Location slot of the RefPacks node."))

        model = g.node("UNETLoader", unet_name=models["diffusion_model"], weight_dtype="default").out(0)
        for name, strength in models["loras"]:
            model = g.node("LoraLoaderModelOnly", model=model, lora_name=name, strength_model=strength).out(0)
        clip = g.node("CLIPLoader", clip_name=models["text_encoder"], type="minimax", device="default").out(0)
        vae = g.node("VAELoader", vae_name=models["vae"]).out(0)

        final_prompt = prompt
        if enhancer["enhance_prompt"]:
            if "{input text}" not in enhancer["task_prompt"]:
                raise ValueError(_t("Walang {input text} ang task_prompt sa Prompt Enhancer node. Doon ilalagay ang prompt mo.", "The task_prompt of the Prompt Enhancer node has no {input text}. Your prompt is inserted there."))
            enhancer_clip = g.node("CLIPLoader", clip_name=enhancer["enhancer_model"], type="minimax", device="default").out(0)
            task = g.node("StringReplace", string=enhancer["task_prompt"], find="{input text}", replace=prompt if image != NO_IMAGE else f"{prompt}\n\nUser Aspect Ratio Selection: {settings['aspect_ratio'].split()[0]}")
            text = g.node("TextGenerateV2", clip=enhancer_clip, prompt=task.out(0), system_prompt=enhancer["system_prompt"],
                          max_length=enhancer["max_length"], thinking=enhancer["thinking"], use_default_template=True, mtp="auto",
                          **{f"images.image{i}": p for i, p in enumerate(pictures, 1)},
                          **{"sampling_mode": "on", "sampling_mode.temperature": enhancer["temperature"],
                             "sampling_mode.top_k": enhancer["top_k"], "sampling_mode.top_p": enhancer["top_p"],
                             "sampling_mode.min_p": 0.0, "sampling_mode.repetition_penalty": 1.0,
                             "sampling_mode.presence_penalty": 0.0, "sampling_mode.seed": enhancer["enhancer_seed"]})
            final_prompt = g.node("JsonExtractString", json_string=text.out(0), key="expanded_caption").out(0)

        if models["triggers"]:
            final_prompt = g.node("StringConcatenate", string_a=models["triggers"], string_b=final_prompt, delimiter=", ").out(0)

        cond = g.node("MiniMaxH3ImageConditioning", clip=clip, vae=vae, prompt=final_prompt,
                      width=size.out(0), height=size.out(1), **{f"images.image_{i}": p for i, p in enumerate(pictures, 1)})
        negative = g.node("ConditioningZeroOut", conditioning=cond.out(0))
        sampled = g.node("KSampler", model=model, positive=cond.out(0), negative=negative.out(0), latent_image=cond.out(1),
                         seed=settings["seed"], steps=models["speed_steps"] or settings["steps"], cfg=settings["cfg"], sampler_name=settings["sampler"],
                         scheduler=settings["scheduler"], denoise=settings["denoise"])
        result = g.node("VAEDecode", samples=sampled.out(0), vae=vae)
        return io.NodeOutput(result.out(0), pictures[0], final_prompt, expand=g.finalize())


class H3ImagePromptViewer(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3ImagePromptViewer",
            display_name="📝 H3 Image Prompt Viewer",
            category=CATEGORY,
            description="Ipinapakita ang prompt na talagang ipinasok sa model. Kung gumagana ang Prompt Enhancer, mahaba at detalyado ito. Kung kapareho lang ng isinulat mo, OFF o hindi gumana ang enhancer.",
            is_output_node=True,
            inputs=[io.String.Input("final_prompt", force_input=True, tooltip="Ikabit sa final_prompt output ng Studio node.")],
        )

    @classmethod
    def execute(cls, final_prompt):
        return io.NodeOutput(ui=ui.PreviewText(f"[{len(final_prompt.split())} words]\n\n{final_prompt}"))


class H3ImageSave(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3ImageSave",
            display_name="💾 H3 Image Save",
            category=CATEGORY,
            description="Ise-save ang resulta sa folder at pangalan na ikaw ang pipili.",
            is_output_node=True,
            inputs=[
                io.Image.Input("images", tooltip="Larawang ise-save."),
                io.String.Input("folder", default="H3_Image_Edit",
                                tooltip="Folder sa computer mo, hal. D:\\MyPictures\\H3. Pangalan lang (hal. MyEdits) = nasa loob ng ComfyUI output. Ginagawa ang folder kung wala pa."),
                io.String.Input("filename", default="h3_edit",
                                tooltip="Pangalan ng file, walang extension. Puwedeng gamitin ang {date} (2026-12-12) at {time} (153045), hal. babe_{date}."),
                io.Combo.Input("format", options=list(IMAGE_FORMATS), default="png", tooltip="png = pinakamaganda at may kasamang workflow. jpg/webp = mas maliit ang file."),
                io.Combo.Input("if_exists", options=["add number", "overwrite"], default="add number",
                               tooltip="Kapag may file nang ganoong pangalan: add number = gagawa ng bago (_2, _3...), walang mapapatungan. overwrite = papalitan ang luma."),
                io.Int.Input("quality", default=95, min=1, max=100, tooltip="Para sa jpg at webp lang. Mas mataas = mas maganda pero mas malaki."),
            ],
            outputs=[io.String.Output(display_name="saved_path", tooltip="Buong path ng huling na-save na file.")],
            hidden=[io.Hidden.prompt, io.Hidden.extra_pnginfo],
        )

    @classmethod
    def execute(cls, images, folder, filename, format, if_exists, quality):
        # join() keeps an absolute folder as it is
        folder = os.path.abspath(os.path.join(folder_paths.get_output_directory(), os.path.expandvars(os.path.expanduser(folder.strip().strip('"')))))
        os.makedirs(folder, exist_ok=True)
        ext = IMAGE_FORMATS[format]
        name = filename.strip().replace("{date}", time.strftime("%Y-%m-%d")).replace("{time}", time.strftime("%H%M%S"))
        name = re.sub(r'[<>:"/\\|?*]', "_", name[:-len(ext)] if name.lower().endswith(ext) else name) or "h3_edit"
        metadata = PngInfo()
        if not args.disable_metadata:
            if cls.hidden.prompt is not None:
                metadata.add_text("prompt", json.dumps(cls.hidden.prompt))
            for key, value in (cls.hidden.extra_pnginfo or {}).items():
                metadata.add_text(key, json.dumps(value))
        for i, image in enumerate(images):
            stem = name if len(images) == 1 else f"{name}_{i + 1}"
            path = os.path.join(folder, stem + ext)
            counter = 1
            while if_exists == "add number" and os.path.exists(path):
                counter += 1
                path = os.path.join(folder, f"{stem}_{counter}{ext}")
            picture = Image.fromarray((image.clamp(0, 1) * 255).byte().cpu().numpy())
            if format == "png":
                picture.save(path, pnginfo=metadata, compress_level=4)
            else:
                picture.save(path, quality=quality)
        return io.NodeOutput(path, ui=ui.PreviewImage(images, cls=cls))


class H3ImageStudioExtension(ComfyExtension):
    async def get_node_list(self):
        return [H3ImageModels, H3ImageSettings, H3ImagePromptEnhancer, H3ImageMakeRefPack, H3ImageRefPacks, H3ImageStudio, H3ImagePromptViewer, H3ImageSave]


async def comfy_entrypoint():
    return H3ImageStudioExtension()
