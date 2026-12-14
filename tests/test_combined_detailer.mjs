import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

let extension, locale = "en";
const app = { registerExtension(e) { extension = e; }, ui: { settings: { getSettingValue: () => locale } } };
const ComfyWidgets = { STRING(node, name) {
    const value = { ...widget(name, "", "text"), inputEl: {}, onRemove() { this.removed = true; } };
    node.widgets.push(value);
    return { widget: value };
} };
vm.runInNewContext(["context_controls", "detailer_panel", "combined_detailer"].map(file =>
    readFileSync(new URL(`../web/${file}.js`, import.meta.url), "utf8")
        .replace(/^import .*;\n/gm, "").replace(/^export /gm, "")).join("\n"), { app, ComfyWidgets });

function widget(name, value, type = "combo") {
    return { name, value, type, hidden: false, options: {}, computeSize: () => [100, 20] };
}
async function make(name, widgets) {
    class Node {
        constructor() { this.widgets = widgets; this.size = [400, 200]; }
        computeSize() { return [300, 100]; }
        setSize(value) { this.size = value; }
        setDirtyCanvas() {}
    }
    await extension.beforeRegisterNodeDef(Node, { name });
    const node = new Node(); node.onNodeCreated(); return node;
}
const optional = widget("eye_bbox_model", "bbox/eye.pt");
const sam = widget("sam_model", "sam_vit_b.pth");
const bbox = widget("face_bbox_model", "OFF");
const toggle = widget("show_optional_models", false, "toggle");
const node = await make("NAIDetectionCombineLoader", [widget("face_segm_model", "segm/face.pt"), toggle, sam, bbox, optional]);
assert.equal(sam.hidden, false); assert.equal(bbox.hidden, false);
const values = node.widgets.map(w => w.value);
assert.equal(optional.hidden, true);
assert.equal(optional.value, "bbox/eye.pt");
toggle.value = true; toggle.callback(true);
assert.equal(optional.hidden, false); assert.equal(optional.type, "combo");
toggle.value = false; toggle.callback(false); node.onConfigure();
assert.deepEqual(node.widgets.map(w => w.value), values);
assert.equal(optional.options.serialize, undefined);
toggle.value = true; node.onConfigure(); assert.equal(optional.hidden, false);
sam.value = "None"; bbox.value = "None"; optional.value = "None";
node.onConfigure();
assert.deepEqual([sam.value, bbox.value, optional.value], ["OFF", "OFF", "OFF"]);
assert.equal(node.widgets[0].value, "segm/face.pt");

const plan = node.widgets.find(w => w.name === "rs_detector_plan");
assert.match(plan.value, /SEGM only/);
assert.equal(plan.hidden, false);
assert.equal(plan.inputEl.readOnly, true);
assert.equal(plan.serializeValue(), undefined);
assert.equal(plan.options.serialize, false);
const progress = ComfyWidgets.STRING(node, "rs_tagger_status").widget;
progress.value = "Ready: SEGM";
const segm = node.widgets[0];
segm.value = "OFF"; segm.callback("OFF");
assert.match(plan.value, /Select SEGM or BBOX/);
assert.equal(progress.removed, true);
assert.equal(node.widgets.includes(progress), false);
bbox.value = "bbox/hand.pt"; bbox.callback(bbox.value);
assert.match(plan.value, /BBOX rectangles/);
sam.value = "sam_vit_b.pth"; sam.callback(sam.value);
assert.match(plan.value, /BBOX \+ SAM/);
segm.value = "segm/face.pt"; segm.callback(segm.value);
assert.match(plan.value, /BBOX \/ SAM are skipped/);
assert.equal(sam.value, "sam_vit_b.pth");
assert.equal(bbox.value, "bbox/hand.pt");
for (const [code, expected] of [["ko", /SEGM만 사용/], ["ja", /SEGMのみ使用/]]) {
    locale = code; node.onConfigure(); assert.match(plan.value, expected);
}
node.inputs = [{ name: "face_segm_model", link: 10 }];
locale = "en"; node.onConnectionsChange();
assert.match(plan.value, /Connected model inputs/);
node.inputs[0].link = null; node.onConnectionsChange();
assert.match(plan.value, /SEGM only/);

const advanced = widget("show_advanced", false, "toggle");
const format = widget("save_format", "PNG");
const quality = widget("webp_quality", 92, "number");
const converted = widget("steps", 28, "converted-widget");
const notice = widget("notice", "error", "text"); notice.options.serialize = false;
const detail = await make("NAIMultiCharacterDetailer", [advanced, format, quality, converted, notice, widget("limit_opus_free", true, "toggle")]);
assert.equal(notice.hidden, false); assert.equal(converted.type, "converted-widget");
assert.equal(detail.widgets.at(-1).hidden, false);
advanced.value = true; advanced.callback(true);
assert.equal(format.hidden, false); assert.equal(quality.hidden, true);
format.value = "WebP lossy"; format.callback(format.value); assert.equal(quality.hidden, false);
advanced.value = false; advanced.callback(false); assert.equal(quality.hidden, true);
advanced.value = true; advanced.callback(true); assert.equal(quality.hidden, false);
format.value = "PNG"; format.callback(format.value); assert.equal(quality.hidden, true);
assert.equal(quality.value, 92);

const mode = widget("close_up_mode", "off"), expanded = widget("show_advanced", true);
const closeUp = ["close_up_width", "close_up_height", "close_up_refine_prompt", "noise"]
    .map((key, i) => widget(key, [1024, 1024, true, 0][i]));
const masks = ["detail_mode", "threshold", "closing", "fill_holes", "dilation", "mask_feather"]
    .map((key, i) => widget(key, ["first", .3, true, true, 8, 8][i]));
const shared = [widget("bbox_threshold", .3), widget("crop_factor", 3), widget("strength", .55)];
const limit = widget("max_regions", 7), protection = widget("limit_opus_free", true);
const classic = await make("NAIMultiCharacterDetailer", [expanded, ...masks, ...shared, limit, protection, mode, ...closeUp]);
const original = classic.widgets.map(w => [w.name, w.value]);
const setMode = value => { mode.value = value; mode.callback(value); };
assert.ok(!mode.hidden && masks.every(w => !w.hidden) && closeUp.every(w => w.hidden));
setMode("highest_confidence");
const noise = closeUp.find(w => w.name === "noise");
assert.ok(limit.hidden && masks.every(w => w.hidden) && [...shared, ...closeUp].every(w => w.hidden === (w === noise)));
assert.equal(protection.value, true);
protection.value = false; protection.callback(false);
assert.equal(noise.hidden, false);
noise.value = .14;
setMode("all");
assert.ok(!limit.hidden && masks.every(w => w.hidden) && closeUp.every(w => !w.hidden));
expanded.value = false; expanded.callback(false);
assert.ok(!mode.hidden && !limit.hidden && closeUp.every(w => !w.hidden));
expanded.value = true; expanded.callback(true);
classic.inputs = [{ name: "close_up_mode", link: 3 }]; classic.onConnectionsChange();
assert.ok([...masks, ...closeUp].every(w => !w.hidden), "a connected mode can use either set of controls");
classic.inputs = [{ name: "threshold", link: 4 }]; classic.onConnectionsChange();
assert.equal(masks[1].hidden, false, "a connected native input keeps its socket");
protection.value = true; protection.callback(true);
assert.equal(noise.hidden, true);
assert.equal(noise.value, .14, "switching on protection preserves the saved img2img noise");
noise.value = 0;
setMode("off"); classic.onConfigure();
assert.ok(masks.every(w => !w.hidden) && closeUp.every(w => w.hidden));
assert.deepEqual(classic.widgets.map(w => [w.name, w.value]), original);
console.log("PASS: classic close-up mode, mask visibility, connected inputs, region cap and Anlas protection");
console.log("PASS: optional controls fold/restore without altering saved inputs; connected inputs and notices retained; WebP quality conditional");
