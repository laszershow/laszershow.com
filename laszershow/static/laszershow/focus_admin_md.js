/* Lightweight, CSP-friendly Markdown toolbar & live preview for Django Admin FocusEntry */
(function () {
  function getCookie(name) {
    var parts = ('; ' + document.cookie).split('; ' + name + '=');
    if (parts.length === 2) {
      return parts.pop().split(';').shift();
    }
    return '';
  }

  function wrapSelection(textarea, prefix, suffix, placeholder) {
    var start = textarea.selectionStart || 0;
    var end = textarea.selectionEnd || 0;
    var selected = textarea.value.slice(start, end) || placeholder;
    var replacement = prefix + selected + suffix;
    textarea.setRangeText(replacement, start, end, 'select');
    textarea.focus();
    textarea.dispatchEvent(new Event('input', { bubbles: true }));
  }

  function initStudio(textarea) {
    if (textarea.dataset.mdStudioReady === '1') {
      return;
    }
    textarea.dataset.mdStudioReady = '1';

    var previewUrl = textarea.dataset.mdPreviewUrl || '';
    var wrapper = document.createElement('div');
    wrapper.className = 'focus-md-studio';

    var toolbar = document.createElement('div');
    toolbar.className = 'focus-md-toolbar';

    var actions = [
      { label: 'H2', prefix: '\n## ', suffix: '\n', placeholder: 'Section heading' },
      { label: 'H3', prefix: '\n### ', suffix: '\n', placeholder: 'Subheading' },
      { label: 'B', prefix: '**', suffix: '**', placeholder: 'bold text' },
      { label: 'I', prefix: '*', suffix: '*', placeholder: 'italic text' },
      { label: 'Quote', prefix: '\n> ', suffix: '\n', placeholder: 'Key takeaway' },
      { label: 'List', prefix: '\n- ', suffix: '\n', placeholder: 'List item' },
      { label: 'Code', prefix: '\n```python\n', suffix: '\n```\n', placeholder: '# code' },
      { label: 'Link', prefix: '[', suffix: '](https://example.com)', placeholder: 'link text' },
      { label: 'Img', prefix: '![', suffix: '](/media/focus/assets/example.svg)', placeholder: 'alt text' },
      { label: 'Table', prefix: '\n| Column A | Column B |\n| --- | --- |\n| ', suffix: ' | value |\n', placeholder: 'item' }
    ];

    actions.forEach(function (act) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'focus-md-btn';
      btn.textContent = act.label;
      btn.addEventListener('click', function () {
        wrapSelection(textarea, act.prefix, act.suffix, act.placeholder);
      });
      toolbar.appendChild(btn);
    });

    var previewBtn = document.createElement('button');
    previewBtn.type = 'button';
    previewBtn.className = 'focus-md-btn';
    previewBtn.textContent = 'Preview';
    toolbar.appendChild(previewBtn);

    var meta = document.createElement('span');
    meta.className = 'focus-md-meta';
    toolbar.appendChild(meta);

    var previewPane = document.createElement('div');
    previewPane.className = 'focus-md-preview is-hidden';

    function updateMeta() {
      var text = (textarea.value || '').trim();
      var words = text ? text.split(/\s+/).length : 0;
      var mins = words ? Math.max(1, Math.ceil(words / 200)) : 0;
      meta.textContent = words + ' words · ' + mins + ' min read';
    }

    var isPreview = false;
    previewBtn.addEventListener('click', function () {
      isPreview = !isPreview;
      previewBtn.classList.toggle('is-active', isPreview);
      previewBtn.textContent = isPreview ? 'Write' : 'Preview';
      textarea.classList.toggle('is-hidden', isPreview);
      previewPane.classList.toggle('is-hidden', !isPreview);

      if (isPreview && previewUrl) {
        previewPane.textContent = 'Rendering Markdown preview...';
        fetch(previewUrl, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
          },
          body: JSON.stringify({ body: textarea.value || '' })
        })
          .then(function (resp) {
            if (!resp.ok) {
              throw new Error('Preview failed (' + resp.status + ')');
            }
            return resp.json();
          })
          .then(function (data) {
            previewPane.innerHTML = data.html || '<em>Nothing to preview yet.</em>';
          })
          .catch(function (err) {
            previewPane.textContent = err.message;
          });
      }
    });

    textarea.addEventListener('input', updateMeta);
    updateMeta();

    textarea.parentNode.insertBefore(wrapper, textarea);
    wrapper.appendChild(toolbar);
    wrapper.appendChild(textarea);
    wrapper.appendChild(previewPane);
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.focus-md-textarea').forEach(initStudio);
  });
})();
