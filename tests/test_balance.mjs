import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const source = readFileSync(new URL("../web/detailer_panel.js", import.meta.url), "utf8");
let calls = 0;
const api = { async fetchApi(path) {
    assert.equal(path, "/rs_nai/balance");
    calls++;
    return { ok: calls < 3, json: async () => ({base: 0, boost: 24, included: 10000, purchased: null}) };
} };
const sandbox = { contextFields: [], api, document: { createElement: () => ({
    setAttribute() {}, addEventListener(name, callback) { this[name] = callback; }
}) } };
vm.runInNewContext(source.replace(/^import .*;$/gm, "").replace(/^export /gm, ""), sandbox);
const node = { onExecuted: () => 123 };
let button, output;
const update = sandbox.addBalance(node, { append(...elements) { [button, output] = elements; } });
update("ko");
assert.equal(node.onExecuted(), 123);
assert.equal(calls, 0);
await button.click();
assert.match(output.textContent, /기본 0%.*유료 부스트 24%\nAnlas.*10,000.*—/);
node.onExecuted();
await new Promise(resolve => setImmediate(resolve));
assert.equal(calls, 2);
await button.click();
assert.equal(output.textContent, "");
assert.match(button.textContent, /조회 실패/);
