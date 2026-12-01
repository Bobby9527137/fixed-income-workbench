(() => {
  "use strict";

  const state = { output: "", seq: 0, timer: null };
  const $ = (id) => document.getElementById(id);

  function toast(message) {
    const el = $("toast");
    el.textContent = message;
    el.hidden = false;
    clearTimeout(el._timer);
    el._timer = setTimeout(() => {
      el.hidden = true;
    }, 1600);
  }

  function resetOutput() {
    state.output = "";
    $("output").textContent = "";
    $("meta").textContent = "";
    $("error").hidden = true;
    $("copy").disabled = true;
  }

  function showOutput(data) {
    state.output = data.output || "";
    $("output").textContent = state.output;
    $("meta").textContent =
      "买入总额 " + (data.amountDisplay || data.amount || "") +
      " 元 → " + (data.amountText || "");
    $("error").hidden = true;
    $("copy").disabled = !state.output;
  }

  function showError(message, hint) {
    state.output = "";
    $("output").textContent = "";
    $("meta").textContent = "";
    $("copy").disabled = true;

    const box = $("error");
    box.innerHTML = "";
    const title = document.createElement("strong");
    title.textContent = message || "处理失败";
    box.appendChild(title);
    if (hint) {
      const detail = document.createElement("span");
      detail.textContent = " " + hint;
      box.appendChild(detail);
    }
    box.hidden = false;
  }

  async function composeNow() {
    const quote = $("quote").value;
    const wind = $("wind").value;
    if (!quote.trim() && !wind.trim()) {
      resetOutput();
      return;
    }

    const seq = ++state.seq;
    try {
      const response = await fetch("/api/compose", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ quote, wind }),
      });
      const data = await response.json();
      if (seq !== state.seq) return;
      if (data.ok) {
        showOutput(data);
      } else {
        showError(data.error, data.hint);
      }
    } catch (error) {
      if (seq !== state.seq) return;
      showError("服务没有响应", "请确认工具仍在运行。");
    }
  }

  function scheduleCompose() {
    clearTimeout(state.timer);
    state.timer = setTimeout(composeNow, 180);
  }

  ["quote", "wind"].forEach((id) => {
    $(id).addEventListener("input", scheduleCompose);
  });

  $("quote-clear").addEventListener("click", () => {
    $("quote").value = "";
    composeNow();
    $("quote").focus();
  });

  $("wind-clear").addEventListener("click", () => {
    $("wind").value = "";
    composeNow();
    $("wind").focus();
  });

  async function fillSample(field) {
    try {
      const response = await fetch("/api/sample");
      const data = await response.json();
      $(field).value = data[field] || "";
      await composeNow();
      toast("已填入示例");
    } catch (error) {
      toast("示例加载失败");
    }
  }

  $("quote-sample").addEventListener("click", () => fillSample("quote"));
  $("wind-sample").addEventListener("click", () => fillSample("wind"));

  $("copy").addEventListener("click", async () => {
    const text = state.output || $("output").textContent || "";
    if (!text) {
      toast("还没有可复制的内容");
      return;
    }
    let ok = false;
    try {
      await navigator.clipboard.writeText(text);
      ok = true;
    } catch (error) {
      const helper = document.createElement("textarea");
      helper.value = text;
      helper.style.position = "fixed";
      helper.style.opacity = "0";
      document.body.appendChild(helper);
      helper.select();
      ok = document.execCommand("copy");
      helper.remove();
    }
    toast(ok ? "已复制" : "复制失败，请手动选择");
  });

  $("quote").focus();
})();
