import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const BASE = new URL(".", import.meta.url).href;
const KEY = "h3i.lang";
const NOTE_FILES = ["links", "defaults", "rules"];
let lang = localStorage.getItem(KEY) === "en" ? "en" : "tg";
let texts = null;
const notes = {};
const original = {};

const nodeDefs = () => {
    const root = document.querySelector("#vue-app") || document.querySelector("[data-v-app]");
    return root?.__vue_app__?.config.globalProperties.$pinia?._s.get("nodeDef")?.nodeDefsByName;
};
const norm = (text) => (text || "").replace(/\r/g, "").trim();
const slotKind = (name) => name.split("_")[0];

async function load() {
    texts = await (await fetch(BASE + "h3i_texts.json")).json();
    for (const key of NOTE_FILES) {
        notes[key] = {};
        for (const code of ["tg", "en"]) notes[key][code] = norm(await (await fetch(`${BASE}notes/${key}.${code}.md`)).text());
    }
}

function applyTooltips() {
    const defs = nodeDefs();
    if (!defs || !texts) return;
    for (const [type, en] of Object.entries(texts.nodes)) {
        const def = defs[type];
        if (!def) continue;
        const saved = (original[type] ??= {
            description: def.backendDescription,
            inputs: Object.fromEntries(Object.entries(def.inputs).map(([name, input]) => [name, input.tooltip])),
            outputs: def.outputs.map((output) => output.tooltip),
        });
        const pick = (taglish, english) => (lang === "en" && english ? english : taglish);
        def.backendDescription = pick(saved.description, en.description);
        for (const [name, input] of Object.entries(def.inputs)) {
            input.tooltip = pick(saved.inputs[name], en.inputs?.[name] ?? texts.slots[slotKind(name)]);
        }
        def.outputs.forEach((output, i) => { output.tooltip = pick(saved.outputs[i], en.outputs?.[output.name]); });
    }
}

function applyGraph() {
    const graph = app.graph;
    if (!graph || !texts) return;
    const code = lang;
    for (const node of graph._nodes || []) {
        for (const pair of texts.titles) {
            if (pair.includes(node.title)) node.title = pair[code === "en" ? 1 : 0];
        }
        const key = texts.notes[node.title];
        if (node.type === "MarkdownNote" && key && notes[key]) {
            const widget = node.widgets?.[0];
            const other = code === "en" ? "tg" : "en";
            if (widget && [notes[key][other], ""].includes(norm(widget.value))) widget.value = notes[key][code];
        }
        for (const widget of node.widgets || []) {
            if (widget.name === "h3i_save_refpack") widget.label = texts.buttons.save_refpack[code];
            if (widget.name === "h3i_upload_voice") widget.label = texts.buttons.upload_voice[code];
            else if (widget.name.startsWith("h3i_upload_")) widget.label = texts.buttons.upload[code].replace("{n}", widget.name.slice(-1));
        }
    }
    for (const group of graph._groups || []) {
        for (const pair of texts.groups) {
            if (pair.includes(group.title)) group.title = pair[code === "en" ? 1 : 0];
        }
    }
    app.canvas?.setDirty(true, true);
}

const apply = () => { applyTooltips(); applyGraph(); };

function buildButton() {
    const bar = document.createElement("div");
    bar.style.cssText = "position:fixed;bottom:14px;left:50%;transform:translateX(-50%);z-index:1000;display:flex;gap:0;border:1px solid #666;border-radius:999px;overflow:hidden;background:#222;font:600 13px sans-serif;box-shadow:0 2px 8px #0008";
    bar.title = "Language / Wika";
    const buttons = {};
    const paint = () => {
        for (const [code, button] of Object.entries(buttons)) {
            button.style.background = code === lang ? "#3f789e" : "transparent";
            button.style.color = code === lang ? "#fff" : "#bbb";
        }
    };
    for (const [code, label] of [["en", "🌐 English"], ["tg", "Taglish"]]) {
        const button = document.createElement("button");
        button.textContent = label;
        button.style.cssText = "border:0;padding:6px 14px;cursor:pointer;background:transparent";
        button.onclick = () => setLang(code, paint);
        buttons[code] = button;
        bar.append(button);
    }
    paint();
    document.body.append(bar);
}

// the built-in upload button exists only for the first image box of a node, so photos 2 to 4 get their own
function addUploadButton(node, n, accept = "image/*") {
    const widget = node.widgets.find((w) => w.name === (n === "voice" ? "voice" : `photo_${n}`));
    const picker = Object.assign(document.createElement("input"), { type: "file", accept });
    picker.onchange = async () => {
        const file = picker.files[0];
        if (!file) return;
        const body = new FormData();
        body.append("image", file);
        body.append("type", "input");
        const data = await (await api.fetchApi("/upload/image", { method: "POST", body })).json();
        const name = data.subfolder ? `${data.subfolder}/${data.name}` : data.name;
        if (!widget.options.values.includes(name)) widget.options.values.push(name);
        widget.value = name;
        widget.callback?.(name);
        app.canvas.setDirty(true, true);
    };
    const button = node.addWidget("button", `h3i_upload_${n}`, null, () => picker.click());
    button.serialize = false;
    button.label = n === "voice" ? (texts?.buttons.upload_voice[lang] ?? "📤 Upload Voice") : (texts?.buttons.upload[lang] ?? "📤 Upload Photo {n}").replace("{n}", n);
}

// the Run result is only sent as data, so the viewer node draws its own read-only text box
function addPromptBox(node) {
    const box = Object.assign(document.createElement("textarea"), { readOnly: true, placeholder: "..." });
    box.style.cssText = "width:100%;height:100%;resize:none;box-sizing:border-box;font:13px sans-serif;background:#1b1b1b;color:#ddd;border:1px solid #555;padding:6px";
    node.addDOMWidget("enhanced_prompt", "customtext", box, { serialize: false, getMinHeight: () => 240 });
    node.size = [Math.max(node.size[0], 560), Math.max(node.size[1], 420)];
    node.onExecuted = (output) => { box.value = output.text?.[0] ?? ""; };
}

function setLang(code, paint) {
    lang = code;
    localStorage.setItem(KEY, code);
    api.fetchApi("/h3i/lang", { method: "POST", body: JSON.stringify({ lang: code }) });
    apply();
    paint?.();
}

app.registerExtension({
    name: "H3ImageStudio.Language",
    async setup() {
        await load();
        buildButton();
        api.fetchApi("/h3i/lang", { method: "POST", body: JSON.stringify({ lang }) });
        apply();
        // node definitions are rebuilt when the list is refreshed; put the chosen language back
        setInterval(() => {
            const def = nodeDefs()?.H3ImageSave;
            if (def && texts && def.inputs.folder.tooltip !== (lang === "en" ? texts.nodes.H3ImageSave.inputs.folder : original.H3ImageSave?.inputs.folder)) applyTooltips();
        }, 2000);
        api.addEventListener("executed", ({ detail }) => {
            const node = app.graph?.getNodeById(Number(detail.node));
            if (node?.comfyClass === "H3ImageMakeRefPack" && detail.output?.text?.[0]) {
                app.extensionManager.toast.add({ severity: "success", summary: texts.toast.saved[lang], detail: detail.output.text[0], life: 8000 });
                app.refreshComboInNodes?.();
            }
        });
    },
    afterConfigureGraph() { apply(); },
    nodeCreated(node) {
        if (node.comfyClass === "H3ImagePromptViewer") addPromptBox(node);
        if (node.comfyClass !== "H3ImageMakeRefPack") return;
        const button = node.addWidget("button", "h3i_save_refpack", null, async () => {
            const flag = node.widgets.find((widget) => widget.name === "save_now");
            flag.value = true;
            try { await app.queuePrompt(0, 1, [String(node.id)]); } finally { flag.value = false; }
        });
        button.serialize = false;
        button.label = texts?.buttons.save_refpack[lang] ?? "💾 I-save ang RefPack";
        for (const n of [2, 3, 4]) addUploadButton(node, n);
        addUploadButton(node, "voice", "audio/*,video/*");
    },
});
