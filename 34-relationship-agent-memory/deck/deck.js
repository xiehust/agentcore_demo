// 34 · 讲解 deck 的翻页、缩放、备注和代码高亮。无依赖、无网络请求。
(function () {
  "use strict";
  var stage = document.getElementById("stage");
  var slides = Array.prototype.slice.call(stage.querySelectorAll(".slide"));
  var notes = document.getElementById("notes");
  var progress = document.getElementById("progress");
  var pageno = document.getElementById("pageno");
  var cur = 0;

  // 每页底部的页码栏
  slides.forEach(function (s, i) {
    var f = document.createElement("div");
    f.className = "foot";
    f.innerHTML = "<span>以人物关系为核心的 Agent Memory · demo 34</span><span>" + (i + 1) + " / " + slides.length + "</span>";
    s.appendChild(f);
  });

  function fit() {
    var k = Math.min(window.innerWidth / 1600, window.innerHeight / 900);
    stage.style.transform = "scale(" + k + ") translate(-50%, -50%)";
    stage.style.transformOrigin = "0 0";
    // translate 在 scale 之后按缩放后的坐标计算，所以用 -50% 对齐中心
    stage.style.left = "50%";
    stage.style.top = "50%";
  }

  function show(i) {
    cur = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach(function (s, j) { s.classList.toggle("active", j === cur); });
    progress.style.width = ((cur + 1) / slides.length * 100) + "%";
    pageno.textContent = (cur + 1) + " / " + slides.length;
    var n = slides[cur].querySelector("aside.notes");
    notes.innerHTML = '<div class="h">演讲者备注 · 第 ' + (cur + 1) + " 页</div>" + (n ? n.innerHTML : "（本页无备注）");
    if (location.hash !== "#" + (cur + 1)) history.replaceState(null, "", "#" + (cur + 1));
  }

  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    switch (e.key) {
      case "ArrowRight": case "ArrowDown": case "PageDown": case " ": case "Enter":
        e.preventDefault(); show(cur + 1); break;
      case "ArrowLeft": case "ArrowUp": case "PageUp": case "Backspace":
        e.preventDefault(); show(cur - 1); break;
      case "Home": show(0); break;
      case "End": show(slides.length - 1); break;
      case "n": case "N": notes.classList.toggle("on"); break;
      case "f": case "F":
        if (document.fullscreenElement) document.exitFullscreen();
        else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
        break;
    }
  });
  // 点击右侧 2/3 下一页，左侧 1/3 上一页
  stage.addEventListener("click", function (e) {
    if (e.target.closest("a")) return;
    if (e.clientX > window.innerWidth / 3) show(cur + 1); else show(cur - 1);
  });
  window.addEventListener("resize", fit);
  window.addEventListener("hashchange", function () {
    var h = parseInt(location.hash.slice(1), 10);
    if (h && h - 1 !== cur) show(h - 1);
  });

  // 极简代码高亮：Python 与 openCypher 片段，按 data-lang 选关键字表。
  var KW = {
    py: "def|return|for|in|if|else|elif|not|and|or|is|None|True|False|import|from|raise|with|as|lambda|max|round|set",
    cypher: "MATCH|WHERE|AND|OR|SET|CREATE|MERGE|ON|RETURN|WITH|CALL|YIELD|IS|NULL|DETACH|DELETE|OPTIONAL|AS|IN"
  };
  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  Array.prototype.forEach.call(document.querySelectorAll("pre.code[data-lang]"), function (pre) {
    var src = pre.textContent, lang = pre.getAttribute("data-lang");
    var kw = new RegExp("^(?:" + KW[lang] + ")\\b");
    var out = "", i = 0, m;
    while (i < src.length) {
      var rest = src.slice(i);
      if ((m = rest.match(lang === "py" ? /^#[^\n]*/ : /^\/\/[^\n]*/))) { out += '<span class="c">' + esc(m[0]) + "</span>"; }
      else if ((m = rest.match(/^("""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')/))) { out += '<span class="s">' + esc(m[0]) + "</span>"; }
      else if ((m = rest.match(/^\$[A-Za-z_]\w*/))) { out += '<span class="n">' + esc(m[0]) + "</span>"; }
      else if ((m = rest.match(/^\d+(?:\.\d+)?/))) { out += '<span class="n">' + m[0] + "</span>"; }
      else if ((m = rest.match(/^[A-Za-z_]\w*/))) {
        var w = m[0];
        if (kw.test(w)) out += '<span class="k">' + w + "</span>";
        else if (src.charAt(i + w.length) === "(") out += '<span class="f">' + w + "</span>";
        else out += w;
      }
      else { m = [rest.charAt(0)]; out += esc(m[0]); }
      i += m[0].length;
    }
    pre.innerHTML = out;
  });

  setTimeout(function () { document.getElementById("help").classList.add("hide"); }, 5000);
  fit();
  var h0 = parseInt(location.hash.slice(1), 10);
  show(h0 ? h0 - 1 : 0);
})();
