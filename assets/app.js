(() => {
  const root = document.documentElement;
  const saved = localStorage.getItem('nt-theme');
  if (saved) root.setAttribute('data-theme', saved);

  // Sticky glass header + Reading Progress Bar
  const header = document.getElementById('siteHeader');
  const progress = document.getElementById('readProgress');
  const onScrollHeader = () => {
    if (header) header.classList.toggle('is-sticky', window.scrollY > 12);
    if (progress) {
      const h = document.documentElement.scrollHeight - window.innerHeight;
      progress.style.width = h > 0 ? Math.min(100, (window.scrollY / h) * 100) + '%' : '0%';
    }
  };
  window.addEventListener('scroll', onScrollHeader, { passive: true });
  onScrollHeader();

  // Theme toggle (Font Awesome sun / moon)
  const themeBtn = document.getElementById('themeToggle');
  const syncThemeIcon = () => {
    if (!themeBtn) return;
    const isDark = root.getAttribute('data-theme') === 'dark';
    themeBtn.innerHTML = isDark
      ? '<i class="fa-solid fa-sun" aria-hidden="true"></i>'
      : '<i class="fa-solid fa-moon" aria-hidden="true"></i>';
    themeBtn.setAttribute('aria-label', isDark ? 'تغییر به حالت روشن' : 'تغییر به حالت تیره');
  };
  syncThemeIcon();
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('nt-theme', next);
      syncThemeIcon();
    });
  }

  // Mobile nav toggle
  const mobBtn = document.getElementById('mobileToggle');
  const mainNav = document.getElementById('mainNav');
  if (mobBtn && mainNav) {
    mobBtn.addEventListener('click', () => mainNav.classList.toggle('open'));
  }

  // Homepage Domain filter pills
  const filterBtns = document.querySelectorAll('.filter-btn');
  const lessonCols = document.querySelectorAll('.lesson-col[data-domain]');
  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const target = btn.dataset.filter;
      lessonCols.forEach(col => {
        const show = target === 'all' || (col.dataset.domain || '').includes(target);
        col.style.display = show ? '' : 'none';
      });
    });
  });

  // Sidebar syllabus filter
  const sideSearch = document.getElementById('sideSearch');
  if (sideSearch) {
    sideSearch.addEventListener('input', () => {
      const q = sideSearch.value.trim().toLowerCase();
      document.querySelectorAll('#syllabusList li').forEach(li => {
        li.style.display = li.textContent.toLowerCase().includes(q) ? '' : 'none';
      });
    });
  }

  // Auto-generate Live Table of Contents
  const tocList = document.getElementById('tocList');
  const articleEl = document.querySelector('.article');
  if (tocList && articleEl) {
    const headings = articleEl.querySelectorAll('h2, h3');
    if (headings.length === 0) {
      const card = tocList.closest('.side-card');
      if (card) card.style.display = 'none';
    } else {
      headings.forEach((h, i) => {
        if (!h.id) h.id = 'sec-' + (i + 1);
        const li = document.createElement('li');
        const a = document.createElement('a');
        a.href = '#' + h.id;
        a.textContent = h.textContent;
        if (h.tagName === 'H3') a.style.paddingRight = '1.5rem';
        li.appendChild(a);
        tocList.appendChild(li);
      });
      const tocLinks = tocList.querySelectorAll('a');
      const obs = new IntersectionObserver(entries => {
        entries.forEach(e => {
          if (e.isIntersecting) {
            tocLinks.forEach(l => l.classList.toggle('active', l.getAttribute('href') === '#' + e.target.id));
          }
        });
      }, { rootMargin: '-95px 0px -70% 0px' });
      headings.forEach(h => obs.observe(h));
    }
  }

  // Copy page link button
  const copyLinkBtn = document.getElementById('copyLinkBtn');
  if (copyLinkBtn) {
    copyLinkBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(window.location.href);
        copyLinkBtn.innerHTML = '<i class="fa-solid fa-check" aria-hidden="true"></i> کپی شد';
        setTimeout(() => {
          copyLinkBtn.innerHTML = '<i class="fa-solid fa-link" aria-hidden="true"></i> کپی لینک';
        }, 1600);
      } catch {}
    });
  }

  // Wrap tables for horizontal scroll
  document.querySelectorAll('.article table').forEach(t => {
    const w = document.createElement('div');
    w.className = 'table-wrap';
    t.parentNode.insertBefore(w, t);
    w.appendChild(t);
  });

  // Convert fenced ```mermaid into <div class="mermaid"> and lazy-load local Mermaid JS
  const mermaidCodes = document.querySelectorAll('.article pre > code.language-mermaid');
  if (mermaidCodes.length > 0) {
    const divs = [];
    mermaidCodes.forEach(code => {
      const pre = code.parentElement;
      const div = document.createElement('div');
      div.className = 'mermaid';
      div.textContent = code.textContent;
      pre.replaceWith(div);
      divs.push(div);
    });
    let mermaidLoaded = false;
    const loadMermaid = () => {
      if (mermaidLoaded) return;
      mermaidLoaded = true;
      const s = document.createElement('script');
      s.src = '/assets/vendor/mermaid/mermaid.min.js';
      s.defer = true;
      s.onload = () => {
        if (window.mermaid) {
          const dark = root.getAttribute('data-theme') === 'dark';
          window.mermaid.initialize({ startOnLoad: false, theme: dark ? 'dark' : 'default' });
          window.mermaid.run({ nodes: divs });
        }
      };
      document.body.appendChild(s);
    };
    const mObs = new IntersectionObserver(entries => {
      if (entries.some(e => e.isIntersecting)) {
        mObs.disconnect();
        loadMermaid();
      }
    }, { rootMargin: '300px' });
    divs.forEach(d => mObs.observe(d));
  }

  // Add copy buttons to code blocks
  document.querySelectorAll('.article pre').forEach(pre => {
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    const b = document.createElement('button');
    b.className = 'copy-btn';
    b.type = 'button';
    b.innerHTML = '<i class="fa-regular fa-copy" aria-hidden="true"></i> کپی کد';
    b.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(pre.innerText);
        b.innerHTML = '<i class="fa-solid fa-check" aria-hidden="true"></i> کپی شد';
        setTimeout(() => {
          b.innerHTML = '<i class="fa-regular fa-copy" aria-hidden="true"></i> کپی کد';
        }, 1400);
      } catch {}
    });
    wrap.appendChild(b);
  });

  // Global Search Modal
  const modal = document.getElementById('searchModal');
  const openSearch = document.getElementById('openSearch');
  const searchInput = document.getElementById('globalSearchInput');
  const searchResults = document.getElementById('globalSearchResults');
  const indexData = window.__NT_SEARCH__ || [];

  const renderSearch = (query) => {
    if (!searchResults) return;
    const q = query.trim().toLowerCase();
    const hits = q
      ? indexData.filter(item =>
          (item.title + ' ' + item.summary + ' ' + item.domain).toLowerCase().includes(q)
        )
      : indexData.slice(0, 8);
    searchResults.innerHTML = hits.length
      ? hits.map(h => `<li><a href="${h.url}"><strong>${h.title}</strong><small>${h.domain} — ${h.summary}</small></a></li>`).join('')
      : '<li style="padding:.8rem;color:var(--fg-muted)">موردی پیدا نشد.</li>';
  };

  if (openSearch && modal && searchInput) {
    openSearch.addEventListener('click', () => {
      modal.classList.add('open');
      renderSearch('');
      setTimeout(() => searchInput.focus(), 40);
    });
    modal.addEventListener('click', e => {
      if (e.target === modal) modal.classList.remove('open');
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') modal.classList.remove('open');
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        modal.classList.add('open');
        renderSearch('');
        setTimeout(() => searchInput.focus(), 40);
      }
    });
    searchInput.addEventListener('input', () => renderSearch(searchInput.value));
  }
})();
