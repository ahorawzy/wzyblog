/* =====================================================
   全站交互脚本（layouts/partials/footer.html 加载）
   - 夜间模式切换（含代码高亮配色切换）
   - 代码高亮（highlight.js 11）、代码块复制按钮 + 语言标签
   - 文章页：目录(TOC)、阅读进度条、图片灯箱、首行缩进辅助
   - 回到顶部
   ===================================================== */
(function () {
  'use strict';

  var root = document.documentElement;
  function $(s, c) { return (c || document).querySelector(s); }
  function $$(s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); }

  /* ---------- 夜间模式 ---------- */
  var btn = $('#theme-toggle');
  var icon = $('#theme-icon');
  function syncTheme() {
    var dark = root.getAttribute('data-theme') === 'dark';
    if (icon) icon.textContent = dark ? '☀️' : '🌙';
    if (btn) {
      var label = dark ? '切换日间模式' : '切换夜间模式';
      btn.setAttribute('aria-label', label);
      btn.setAttribute('title', label);
    }
    var l = $('#hl-light'), d = $('#hl-dark');
    if (l) l.media = dark ? 'not all' : 'all';
    if (d) d.media = dark ? 'all' : 'not all';
  }
  if (btn) {
    btn.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('wzy-theme', next); } catch (e) {}
      syncTheme();
    });
  }
  syncTheme();

  /* ---------- 代码高亮 + 复制按钮 ---------- */
  function detectLang(pre, code) {
    var m = /(?:^|\s)language-([\w+-]+)/.exec(code.className || '');
    if (m) return m[1];
    var cls = (pre.className || '').split(/\s+/);
    for (var i = 0; i < cls.length; i++) {
      if (cls[i] && cls[i] !== 'hljs' && window.hljs && hljs.getLanguage(cls[i])) return cls[i];
    }
    return '';
  }

  function copyText(text, done) {
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); } catch (e) {}
      document.body.removeChild(ta); done();
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else { fallback(); }
  }

  $$('pre').forEach(function (pre) {
    if (pre.closest('.code-block')) return;
    var code = pre.querySelector('code');
    if (!code) return;
    var lang = detectLang(pre, code);
    // 已由 Hugo(chroma) 着色的块不再二次高亮
    if (lang && window.hljs && hljs.getLanguage(lang) && !pre.closest('.highlight')) {
      code.classList.add('language-' + lang);
      try { hljs.highlightElement(code); } catch (e) {}
    }
    var wrap = document.createElement('div');
    wrap.className = 'code-block';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    if (lang) {
      var tag = document.createElement('span');
      tag.className = 'code-lang';
      tag.textContent = lang;
      wrap.appendChild(tag);
    }
    var cb = document.createElement('button');
    cb.type = 'button';
    cb.className = 'code-copy';
    cb.textContent = '复制';
    cb.setAttribute('aria-label', '复制代码');
    cb.addEventListener('click', function () {
      copyText(code.textContent, function () {
        cb.textContent = '已复制';
        cb.classList.add('done');
        setTimeout(function () { cb.textContent = '复制'; cb.classList.remove('done'); }, 1600);
      });
    });
    wrap.appendChild(cb);
  });

  /* ---------- 回到顶部 + 阅读进度 ---------- */
  var top = $('#back-to-top');
  var bar = $('#reading-progress');
  var isPage = document.body.getAttribute('data-kind') === 'page';
  var ticking = false;
  function onScroll() {
    var y = window.pageYOffset || root.scrollTop;
    if (top) top.hidden = y < 600;
    if (bar && isPage) {
      var h = root.scrollHeight - window.innerHeight;
      bar.style.transform = 'scaleX(' + (h > 0 ? Math.min(1, y / h) : 0) + ')';
    }
    ticking = false;
  }
  window.addEventListener('scroll', function () {
    if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
  }, { passive: true });
  if (top) top.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
  onScroll();

  /* ---------- 以下仅文章/页面正文 ---------- */
  var body = $('.article-body') || $('.page-body');
  if (!body) return;

  // 仅含图片的段落：不缩进、居中
  $$('p', body).forEach(function (p) {
    if (p.children.length === 1 && !p.textContent.trim() &&
        (p.firstElementChild.tagName === 'IMG' || (p.firstElementChild.tagName === 'A' && p.firstElementChild.querySelector('img')))) {
      p.classList.add('no-indent', 'img-only');
    }
  });

  // 图片灯箱
  var box = null;
  function closeBox() { if (box) { box.remove(); box = null; document.removeEventListener('keydown', onKey); } }
  function onKey(e) { if (e.key === 'Escape') closeBox(); }
  body.addEventListener('click', function (e) {
    var img = e.target;
    if (!img || img.tagName !== 'IMG' || img.closest('a')) return;
    closeBox();
    box = document.createElement('div');
    box.className = 'lightbox';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-label', '图片预览');
    var big = document.createElement('img');
    big.src = img.currentSrc || img.src;
    big.alt = img.alt || '';
    box.appendChild(big);
    box.addEventListener('click', closeBox);
    document.body.appendChild(box);
    document.addEventListener('keydown', onKey);
  });

  // 目录：自带 tocify 的整页 HTML 文章（宽版式）不再重复生成
  if (!$('.article-body')) return;
  if ($('.tocify') || $('#TOC')) return;
  var heads = $$('h2, h3', body).filter(function (h) { return !h.closest('.tocify, .code-block, blockquote'); });
  if (heads.length < 3) return;

  var nav = document.createElement('details');
  nav.className = 'toc';
  var sum = document.createElement('summary');
  sum.textContent = '目录';
  nav.appendChild(sum);
  var ul = document.createElement('ul');
  var links = [];
  heads.forEach(function (h, i) {
    if (!h.id) {
      var holder = h.parentElement && h.parentElement.id ? h.parentElement.id : '';
      h.id = holder || ('sec-' + (i + 1));
    }
    var li = document.createElement('li');
    li.className = h.tagName === 'H3' ? 'l3' : 'l2';
    var a = document.createElement('a');
    a.href = '#' + h.id;
    a.textContent = h.textContent.trim();
    li.appendChild(a);
    ul.appendChild(li);
    links.push({ a: a, h: h });
  });
  nav.appendChild(ul);
  var anchor = body.parentNode;
  anchor.insertBefore(nav, body);

  var wide = window.matchMedia('(min-width: 1300px)');
  function syncOpen() { if (wide.matches) nav.setAttribute('open', ''); else nav.removeAttribute('open'); }
  syncOpen();
  if (wide.addEventListener) wide.addEventListener('change', syncOpen);

  var tTick = false;
  function spy() {
    var cur = links[0];
    for (var i = 0; i < links.length; i++) {
      if (links[i].h.getBoundingClientRect().top - 90 <= 0) cur = links[i]; else break;
    }
    links.forEach(function (l) { l.a.classList.toggle('active', l === cur); });
    tTick = false;
  }
  window.addEventListener('scroll', function () {
    if (!tTick) { tTick = true; requestAnimationFrame(spy); }
  }, { passive: true });
  spy();
})();
