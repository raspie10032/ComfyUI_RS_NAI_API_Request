import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

class Element {
    constructor() { this.children = []; this.dataset = {}; this.classList = { add() {} }; }
    append(...children) { this.children.push(...children); }
    replaceChildren(...children) { this.children = children; }
    setAttribute() {}
    addEventListener(type, fn) { this[`on${type}`] = fn; }
    querySelectorAll() { return []; }
}
const app = { ui: { settings: { getSettingValue: () => "en" } } };
const sandbox = { document: { createElement: () => new Element() } };
vm.runInNewContext(["context_controls", "detailer_panel"].map(file => readFileSync(new URL(`../web/${file}.js`, import.meta.url), "utf8")
    .replace(/^import .*;\n/gm, "").replace(/^export /gm, "")).join("\n") + "\nthis.addPanel=addSettingsPanel;", sandbox);

for (const initialLink of [null, 3]) {
    const size = () => [200, 90];
    const prompt = { name: "prompt", type: "text", value: "original", hidden: false, inputEl: { hidden: false }, computeSize: size };
    // Current ComfyUI reports connection suppression through hidden as well.
    const steps = { name: "steps", type: "number", value: 28, hidden: true, visibility: { suppression: { byExtension: false } } };
    const inputs = [{ name: "prompt", widget: { name: "prompt" }, link: initialLink }, { name: "steps", widget: { name: "steps" }, link: 4 }];
    const node = {
        widgets: [prompt, steps], inputs, properties: {}, size: [400, 700],
        addDOMWidget(name, type, element, options) { const w = { name, type, element, options }; this.widgets.push(w); return w; },
        addWidget(type, name, value, callback) { const w = { name, type, value, callback }; this.widgets.push(w); return w; },
        setSize(v) { this.size = v; }, computeSize() { return this.size; }, setDirtyCanvas() {},
    };
    sandbox.addPanel(node, app, { name: "NovelAIGenerator", input: { required: { prompt: ["STRING", { multiline: true }], steps: ["INT"] } } }, { pages: [["prompt", "steps"]], connections: [] });
    const panel = node.rsNaiSettingsPanel;
    assert.equal(steps.type, "number");
    assert.equal(steps.hidden, false, "connected native widgets keep a row even when initially connection-suppressed");
    assert.equal(steps.computeSize()[1], 20);
    for (let cycle = 0; cycle < 3; cycle++) {
        inputs[0].link = 3; panel.refresh();
        assert.equal(prompt.type, "text");
        assert.equal(prompt.hidden, false);
        assert.equal(prompt.computeSize()[1], 20, "connected text gets a compact socket row");
        assert.equal(prompt.inputEl.hidden, true, "native text editor stays inside the panel");
        panel.setMode("classic");
        assert.equal(prompt.computeSize, size, "classic restores the original sizing function");
        assert.equal(steps.computeSize, undefined, "classic restores an absent sizing function");
        assert.equal(steps.hidden, false, "connection suppression must not become extension suppression");
        panel.setMode("panel");
        inputs[0].link = null; panel.refresh();
        assert.equal(prompt.type, "rs-nai-panel-hidden");
        assert.equal(prompt.computeSize()[1], -4, "disconnect releases the socket row");
        panel.setMode("classic");
        assert.equal(prompt.type, "text");
        assert.equal(prompt.hidden, false);
        assert.equal(prompt.inputEl.hidden, false);
        assert.equal(prompt.computeSize, size);
        panel.setMode("panel");
    }
    assert.equal(prompt.value, "original");
    assert.equal(steps.value, 28);
    assert.equal(node.inputs, inputs);
    assert.equal(inputs[1].link, 4);
    assert.equal(node.widgets.filter(w => w.serialize === false).length, 2);
}
console.log("PASS: connected text/numeric socket rows, loaded connections, disconnect/reconnect, classic restoration, values and input identity");

for (const lang of ["ko", "en", "ja"]) {
    const mode = ["off", "highest_confidence", "all"];
    const values = { detail_mode: "first", max_regions: 5, limit_opus_free: true, bbox_threshold: .3, crop_factor: 3,
        threshold: .3, dilation: 8, close_up_mode: "off", close_up_width: 1024, close_up_height: 1024,
        close_up_refine_prompt: true, noise: 0 };
    const dimension = ["INT", { min: 64, max: 4096, step: 64 }];
    const optional = { detail_mode: [["all", "first"]], close_up_mode: [mode], close_up_width: dimension, close_up_height: dimension };
    const node = {
        widgets: Object.entries(values).map(([name, value]) => ({ name, value })), inputs: [],
        addDOMWidget(name, type, element, options) { return { name, type, element, options }; },
        addWidget(type, name, value, callback) { return { type, name, value, callback }; },
        setDirtyCanvas() {},
    };
    app.ui.settings.getSettingValue = () => lang;
    sandbox.addPanel(node, app, { name: "NAIMultiCharacterDetailer", input: { optional } });
    const { root, refresh } = node.rsNaiSettingsPanel;
    const fields = () => root.children.flatMap(el => el.children).filter(el => el.dataset.field);
    const field = name => fields().find(el => el.dataset.field === name);
    const edit = (name, value) => {
        const input = field(name).children.at(-1);
        if (input.type === "checkbox") input.checked = value;
        else input.value = value;
        input.onchange();
    };
    const tab = index => { node.properties.rsNaiDetailerTab = index; refresh(); };
    const chips = () => root.children.find(el => el.className === "rs-chips").children.map(el => el.textContent).join(" ");
    const choices = field("close_up_mode").children.at(-1).children;
    assert.deepEqual(choices.map(el => el.value), mode);
    assert.notEqual(choices[2].textContent, field("detail_mode").children.at(-1).children[0].textContent);
    if (lang !== "en") {
        const locale = JSON.parse(readFileSync(new URL(`../locales/${lang}/nodeDefs.json`, import.meta.url), "utf8")).NAIMultiCharacterDetailer;
        assert.deepEqual(choices.map(el => el.textContent), Object.values(locale.inputs.close_up_mode.options));
        assert.ok(locale.outputs["3"].name);
    }
    edit("close_up_mode", "highest_confidence");
    assert.ok(!field("detail_mode") && !field("max_regions"));
    assert.match(chips(), /1/);
    const hint = () => root.children.find(el => el.className === "rs-hint").textContent;
    assert.match(hint(), /Focused Inpainting.*1024.*28/);
    assert.match(hint(), { ko: /28로 낮춥니다/, en: /capped at 28/, ja: /28に制限/ }[lang]);
    tab(1);
    assert.ok(field("bbox_threshold") && field("crop_factor") && !field("noise") && field("close_up_refine_prompt"));
    assert.ok(!field("threshold") && !field("dilation"));
    assert.equal(field("close_up_height").children.at(-1).step, "64");
    edit("close_up_width", "1089");
    assert.equal(node.widgets.find(w => w.name === "close_up_width").value, 1088);
    tab(0);
    assert.equal(field("limit_opus_free").children.at(-1).checked, true, "oversized input cannot disable protection");
    edit("limit_opus_free", false);
    assert.match(hint(), /img2img.*Anlas/);
    tab(1);
    assert.ok(field("noise"));
    tab(0);
    edit("close_up_mode", "all");
    assert.ok(!field("detail_mode") && field("max_regions"));
    assert.match(chips(), /5/, "all overrides the saved first-region choice");
    node.inputs = [{ name: "close_up_mode", link: 12 }, { name: "limit_opus_free", link: 14 }]; refresh();
    assert.ok(field("detail_mode"));
    assert.match(hint(), /Focused Inpainting.*img2img/);
    tab(1);
    assert.ok(field("threshold") && field("close_up_width"));
    node.inputs = []; tab(0);
    edit("limit_opus_free", true);
    edit("close_up_mode", "off");
    assert.equal(field("detail_mode").children.at(-1).value, "first");
    assert.equal(field("limit_opus_free").children.at(-1).checked, true);
    tab(1);
    assert.ok(field("dilation") && !field("noise") && !field("close_up_refine_prompt"));
}
console.log("PASS: Korean, English and Japanese close-up choices, field visibility, dimensions, cap and protection");
