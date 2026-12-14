import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

for (const order of [["combined_detailer", "generation_context"], ["generation_context", "combined_detailer"]]) {
    const extensions = [];
    let locale = "ko";
    const app = { registerExtension(e) { extensions.push(e); }, ui: { settings: { getSettingValue: () => locale } } };
    const widget = (name, value) => ({ name, value, type: "number", hidden: false, options: {}, computeSize: () => [100, 20] });
    const ComfyWidgets = { STRING(node, name) {
        const w = { ...widget(name, ""), inputEl: {} };
        node.widgets.push(w); return { widget: w };
    } };
    for (const file of order) vm.runInNewContext(["context_controls", "detailer_panel", file].map(module =>
        readFileSync(new URL(`../web/${module}.js`, import.meta.url), "utf8")
            .replace(/^import .*;\n/gm, "").replace(/^export /gm, "")).join("\n"), { app, ComfyWidgets });
    for (const name of ["NovelAIGenerator", "NAIImg2ImgNode", "NAIMultiCharacterDetailer"]) {
        class Node {
            constructor() {
                this.widgets = Object.entries({ prompt: "keep me", model: "NAI Diffusion V5 Full", seed: 222,
                    width: 768, strength: .3, sampler: "k_euler", scheduler: "native", show_advanced: false,
                    limit_opus_free: true, use_context_settings: true }).map(([k, v]) => widget(k, v));
                if (name === "NAIMultiCharacterDetailer") this.widgets.push(widget("close_up_mode", "off"));
                this.inputs = [{ name: "nai_context", link: null }]; this.size = [300, 200];
            }
            computeSize() { return [300, 100]; }
            setSize(s) { this.size = s; }
            setDirtyCanvas() {}
            addWidget(type, name, value, callback, options) {
                const w = { type, name, value, callback, options }; this.widgets.push(w); return w;
            }
        }
        for (const e of extensions) await e.beforeRegisterNodeDef(Node, { name });
        const n = new Node(); n.onNodeCreated();
        const get = key => n.widgets.find(w => w.name === key);
        const values = n.widgets.filter(w => w.serialize !== false).map(w => w.value);
        assert.equal(get("prompt").hidden, false);
        if (name !== "NAIMultiCharacterDetailer") {
            const button = n.widgets.find(w => w.type === "button");
            assert.equal(get("scheduler").hidden, true);
            button.callback();
            assert.equal(get("scheduler").hidden, false);
            button.callback();
            assert.equal(get("scheduler").hidden, true);
            assert.equal(button.serializeValue(), undefined);
        }
        n.inputs[0].link = 42; n.onConnectionsChange();
        for (const key of ["prompt", "model", "sampler"]) assert.equal(get(key).hidden, true);
        for (const key of ["seed", "strength", "limit_opus_free", "use_context_settings"]) assert.equal(get(key).hidden, false);
        get("show_advanced").value = true; get("show_advanced").callback?.();
        assert.equal(get("prompt").hidden, true);
        n.onConfigure(); assert.equal(get("model").hidden, true);
        get("use_context_settings").value = false; get("use_context_settings").callback();
        assert.equal(get("prompt").hidden, false);
        get("use_context_settings").value = true; get("use_context_settings").callback();
        n.inputs[0].link = null; n.onConnectionsChange();
        assert.equal(get("prompt").value, "keep me"); assert.equal(get("prompt").hidden, false);
        get("show_advanced").value = false;
        assert.deepEqual(n.widgets.filter(w => w.serialize !== false).map(w => w.value), values);
        assert.equal(get("rs_nai_context_status").serializeValue(), undefined);
        assert.equal(n.widgets.filter(w => w.name === "rs_nai_context_status").length, 1);
        n.inputs.push({ name: "characterPrompts", link: 99 });
        const pipeHints = { ko: /중심 좌표/, en: /center positions/, ja: /中心座標/ };
        for (const code of ["ko", "en", "ja"]) {
            locale = code;
            n.onConnectionsChange();
            assert.match(get("rs_nai_context_status").value, pipeHints[code]);
            n.inputs[0].link = 42;
            n.onConnectionsChange();
            assert.doesNotMatch(get("rs_nai_context_status").value, pipeHints[code]);
            n.inputs[0].link = null;
        }
        n.inputs.pop();
        if (name === "NAIMultiCharacterDetailer") {
            n.inputs[0].link = 42;
            const expected = {en: /NovelAI correction/, ko: /NAI로 보정/, ja: /NAIで補正/};
            for (const code of ["ko", "en", "ja"]) {
                locale = code;
                for (const enabled of [true, false]) {
                    get("use_context_settings").value = enabled;
                    get("use_context_settings").callback();
                    assert.match(get("rs_nai_context_status").value, expected[code]);
                    assert.equal(get("prompt").hidden, enabled);
                    assert.equal(get("preview_only"), undefined);
                    const saved = n.widgets.filter(w => w.serialize !== false).map(w => w.value);
                    n.onConfigure();
                    assert.deepEqual(n.widgets.filter(w => w.serialize !== false).map(w => w.value), saved);
                    assert.match(get("rs_nai_context_status").value, expected[code]);
                    for (const mode of ["highest_confidence", "all"]) {
                        get("close_up_mode").value = mode; get("close_up_mode").callback(mode);
                        assert.match(get("rs_nai_context_status").value, /Focused Inpainting.*1024.*28/);
                        assert.equal(get("limit_opus_free").value, true);
                        get("limit_opus_free").value = false; get("limit_opus_free").callback(false);
                        assert.match(get("rs_nai_context_status").value, /img2img.*Anlas/);
                        get("limit_opus_free").value = true; get("limit_opus_free").callback(true);
                    }
                    n.inputs.push({ name: "close_up_mode", link: 41 }, { name: "limit_opus_free", link: 42 });
                    n.onConnectionsChange();
                    assert.match(get("rs_nai_context_status").value, /(?:실행 시|run time|実行時).*Focused Inpainting.*img2img/);
                    n.inputs.splice(-2);
                    get("close_up_mode").value = "off"; get("close_up_mode").callback("off");
                    assert.match(get("rs_nai_context_status").value, expected[code]);
                }
            }
        }
    }
}
console.log("PASS: context folding, seeds, manual fallback, correction in both context modes in three languages, extension load order");
