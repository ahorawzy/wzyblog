/* =====================================================
   主页全文搜索（layouts/index.html 使用）
   - 数据源：/searchindex.json（Hugo 构建时生成，含每篇正文纯文本）
   - 匹配：按正文内容（非仅标题）模糊匹配，空格分隔多个关键词 AND
   - 片段：取首个命中词上下文，关键词高亮
   ===================================================== */
(function () {
  'use strict';

  var input = document.getElementById('search-input');
  if (!input) return;

  var resultsEl = document.getElementById('search-results');
  var statusEl = document.getElementById('search-status');
  var holder = document.getElementById('search-index-url');

  var INDEX_URL = (holder && holder.getAttribute('data-url')) || '/searchindex.json';
  var LIMIT = 100;                 // 结果上限
  var SNIPPET_RADIUS = 55;         // 片段上下文半宽（字符）
  var idx = null;                  // 索引缓存
  var loading = false;
  var loadFailed = false;

  function setStatus(text) {
    if (text) { statusEl.textContent = text; statusEl.hidden = false; }
    else { statusEl.textContent = ''; statusEl.hidden = true; }
  }

  function fetchIndex() {
    if (idx) return Promise.resolve(idx);
    if (loadFailed) return Promise.resolve(null);
    if (loading) {
      return new Promise(function (resolve) {
        var t = setInterval(function () {
          if (idx || loadFailed) { clearInterval(t); resolve(idx || null); }
        }, 100);
      });
    }
    loading = true;
    setStatus('正在加载全文索引…');
    return fetch(INDEX_URL)
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (data) {
        idx = data; loading = false; loadFailed = false;
        setStatus('');
        return idx;
      })
      .catch(function () {
        loading = false; loadFailed = true;
        setStatus('全文索引加载失败，请刷新页面重试。');
        return null;
      });
  }

  function escapeReg(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  /* 在 text 中用 <mark> 高亮所有关键词（不区分大小写） */
  function highlight(text, terms) {
    if (!terms.length) return text;
    var re = new RegExp('(' + terms.map(escapeReg).join('|') + ')', 'gi');
    return text.replace(re, '<mark>$1</mark>');
  }

  /* 取正文中首个命中词附近的片段 */
  function makeSnippet(text, terms) {
    var low = text.toLowerCase();
    var bestPos = -1;
    var bestTerm = '';
    for (var i = 0; i < terms.length; i++) {
      var pos = low.indexOf(terms[i]);
      if (pos >= 0 && (bestPos < 0 || pos < bestPos)) { bestPos = pos; bestTerm = terms[i]; }
    }
    if (bestPos < 0) return '';
    var start = Math.max(0, bestPos - SNIPPET_RADIUS);
    var end = Math.min(text.length, bestPos + bestTerm.length + SNIPPET_RADIUS);
    var snippet = text.slice(start, end).trim();
    if (start > 0) snippet = '…' + snippet;
    if (end < text.length) snippet = snippet + '…';
    return highlight(snippet, terms);
  }

  function search(query) {
    var terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) {
      resultsEl.innerHTML = '';
      resultsEl.hidden = true;
      setStatus('');
      return;
    }

    var hits = [];
    for (var i = 0; i < idx.length; i++) {
      var doc = idx[i];
      var low = doc.text.toLowerCase();
      var score = 0;
      var allMatched = true;
      for (var j = 0; j < terms.length; j++) {
        var pos = low.indexOf(terms[j]);
        if (pos < 0) { allMatched = false; break; }
        score += 1 + Math.max(0, 1000 - Math.floor(pos / 40)); // 命中词靠前加权
      }
      if (allMatched) hits.push({ doc: doc, score: score });
    }

    hits.sort(function (a, b) {
      if (b.score !== a.score) return b.score - a.score;
      return a.doc.date < b.doc.date ? 1 : (a.doc.date > b.doc.date ? -1 : 0);
    });

    render(hits, terms);
  }

  function render(hits, terms) {
    var total = hits.length;
    setStatus(total === 0
      ? '没有找到包含“' + terms.join(' ') + '”的文章，换个关键词试试。'
      : '找到 ' + total + ' 篇' + (total > LIMIT ? '（仅显示前 ' + LIMIT + ' 篇）' : ''));

    var html = '';
    var shown = Math.min(total, LIMIT);
    for (var i = 0; i < shown; i++) {
      var doc = hits[i].doc;
      var cats = doc.categories && doc.categories.length ? doc.categories.join(' · ') : '';
      html += '<li class="search-item">'
        + '<a class="search-title" href="' + doc.url + '">' + (doc.title || doc.url) + '</a>'
        + '<div class="search-meta">' + doc.date + (cats ? ' · ' + cats : '') + '</div>'
        + '<div class="search-snippet">' + makeSnippet(doc.text, terms) + '</div>'
        + '</li>';
    }
    resultsEl.innerHTML = html;
    resultsEl.hidden = total === 0;
  }

  var timer = null;
  input.addEventListener('input', function () {
    clearTimeout(timer);
    var query = input.value;
    timer = setTimeout(function () {
      if (!query.trim()) {
        resultsEl.innerHTML = '';
        resultsEl.hidden = true;
        setStatus('');
        return;
      }
      fetchIndex().then(function (data) {
        if (!data) return;
        if (input.value !== query) return; // 输入已变化，丢弃过期结果
        search(query);
      });
    }, 150);
  });

  /* 支持回车直接触发（无需等待防抖） */
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') {
      clearTimeout(timer);
      var query = input.value;
      if (!query.trim()) return;
      fetchIndex().then(function (data) {
        if (!data) return;
        search(query);
      });
    }
  });
})();
