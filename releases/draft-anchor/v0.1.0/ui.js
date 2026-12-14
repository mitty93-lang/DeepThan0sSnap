"use strict";
const by = id => document.getElementById(id);
const file = by("file"), source = by("source"), status = by("status");
const instruction = by("instruction"), draft = by("draft"), result = by("result");
let current = null, task = 0, approved = null;

function resetReview() {
  approved = null;
  result.hidden = true;
  by("original").textContent = "";
  by("replacement").textContent = "";
  by("preview").value = "";
}

file.addEventListener("change", async () => {
  const version = ++task;
  resetReview(); current = null; source.value = ""; draft.disabled = true;
  const selected = file.files[0];
  if (!selected) return;
  if (selected.size > 250000 || !/\.(txt|md)$/i.test(selected.name)) {
    status.textContent = "Choose a UTF-8 .txt or .md file no larger than 250 KB.";
    return;
  }
  try {
    const bytes = await selected.arrayBuffer();
    if (version !== task) return;
    const decoder = new TextDecoder("utf-8", {fatal:true,ignoreBOM:true});
    let raw = decoder.decode(bytes);
    const bom = raw.startsWith("\ufeff");
    if (bom) raw = raw.slice(1);
    const crlf = raw.includes("\r\n");
    const plain = raw.replaceAll("\r\n", "\n");
    if (/\r|[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(plain) || (crlf && /(^|[^\r])\n/.test(raw)) || !plain.trim()) {
      throw Error("Choose a nonempty text file with consistent LF or CRLF line endings.");
    }
    current = {name:selected.name,plain,bom,crlf};
    source.value = plain;
    status.textContent = "File ready. Select an excerpt, or leave nothing selected to edit the whole file.";
    draft.disabled = false;
  } catch (err) {
    if (version === task) status.textContent = err.message;
  }
});

draft.addEventListener("click", async () => {
  if (!current) return;
  const version = ++task;
  const {plain} = current;
  let left = source.selectionStart, right = source.selectionEnd;
  if (left === right) { left = 0; right = plain.length; }
  const selection = plain.slice(left,right), direction = instruction.value.trim();
  resetReview();
  if (!selection.trim() || selection.length > 2400 || !direction || direction.length > 400) {
    status.textContent = "Select at most 2,400 characters and enter an editing instruction.";
    return;
  }
  draft.disabled = true;
  status.textContent = "The local model is preparing a draft.";
  try {
    const response = await fetch("/draft", {method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({selection,instruction:direction})});
    const json = await response.json();
    if (version !== task) return;
    if (!response.ok) throw Error(json.error || "Draft failed.");
    const replacement = json.replacement;
    if (typeof replacement !== "string" || replacement === selection) {
      status.textContent = "The draft did not change the selected text.";
      return;
    }
    approved = plain.slice(0,left) + replacement + plain.slice(right);
    by("original").textContent = selection;
    by("replacement").textContent = replacement;
    by("preview").value = approved;
    result.hidden = false;
    status.textContent = "Review the replacement, then save a new copy or discard it.";
  } catch (err) {
    if (version === task) status.textContent = err.message;
  } finally {
    if (version === task) draft.disabled = false;
  }
});

by("discard").addEventListener("click", () => {
  resetReview();
  status.textContent = "Draft discarded. Your source file is unchanged.";
});
by("save").addEventListener("click", () => {
  if (approved === null || !current) return;
  const body = (current.bom ? "\ufeff" : "") + (current.crlf ? approved.replaceAll("\n","\r\n") : approved);
  const url = URL.createObjectURL(new Blob([body], {type:"text/plain;charset=utf-8"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = current.name.replace(/\.(txt|md)$/i, ".edited.$1");
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
  status.textContent = "Edited copy sent to your browser's downloads. The original is unchanged.";
});
