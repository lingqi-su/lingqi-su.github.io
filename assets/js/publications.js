/*
 * publications.js
 * Progressive enhancement for the publications list and paper detail pages.
 * No framework and no dependencies. Without JavaScript every publication,
 * abstract disclosure, citation and BibTeX entry remains readable; the copy
 * buttons simply stay inert or hidden.
 */
(function () {
  'use strict';

  if (window.__publicationsJsLoaded) {
    return;
  }
  window.__publicationsJsLoaded = true;

  function toArray(list) {
    return Array.prototype.slice.call(list);
  }

  /* ----- copy formatted citation and BibTeX ----- */

  function copyWithFallback(text, html, onDone) {
    function legacyFallback() {
      var helper = document.createElement('textarea');
      helper.value = text;
      helper.setAttribute('readonly', '');
      helper.style.position = 'absolute';
      helper.style.left = '-9999px';
      document.body.appendChild(helper);
      helper.select();
      var ok = false;
      try {
        ok = document.execCommand('copy');
      } catch (err) {
        ok = false;
      }
      document.body.removeChild(helper);
      onDone(ok);
    }

    function plainClipboard() {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () {
          onDone(true);
        }, legacyFallback);
      } else {
        legacyFallback();
      }
    }

    if (html && navigator.clipboard && typeof window.ClipboardItem === 'function') {
      var payload = null;
      try {
        payload = new ClipboardItem({
          'text/plain': new Blob([text], { type: 'text/plain' }),
          'text/html': new Blob([html], { type: 'text/html' })
        });
      } catch (err) {
        payload = null;
      }
      if (payload) {
        navigator.clipboard.write([payload]).then(function () {
          onDone(true);
        }, plainClipboard);
        return;
      }
    }
    plainClipboard();
  }

  function flashLabel(button, message) {
    var original = button.getAttribute('data-label') || button.textContent;
    button.setAttribute('data-label', original);
    button.textContent = message;
    window.clearTimeout(button._copyTimer);
    button._copyTimer = window.setTimeout(function () {
      button.textContent = original;
    }, 2000);
  }

  function initCopyButtons() {
    var buttons = toArray(document.querySelectorAll('.copy-button'));
    buttons.forEach(function (button) {
      button.hidden = false;
      button.addEventListener('click', function () {
        var source = document.getElementById(button.getAttribute('data-copy'));
        if (!source) {
          return;
        }
        var isPre = source.tagName.toLowerCase() === 'pre';
        var text = source.textContent;
        if (!isPre) {
          text = text.replace(/\s+/g, ' ').trim();
        }
        var html = isPre ? null : source.innerHTML;
        copyWithFallback(text, html, function (ok) {
          var labels = document.body.dataset;
          flashLabel(button, ok ? labels.success : labels.failure);
        });
      });
    });
  }

  function init() {
    initCopyButtons();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
