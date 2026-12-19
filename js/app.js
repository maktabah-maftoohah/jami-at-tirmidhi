const UI_STRINGS = {
  ms: {
    loading: 'Memuatkan kandungan...',
    searchPlaceholder: 'Cari nombor atau teks hadis...',
    noResults: 'Tiada hadis sepadan ditemui.',
    hadithLabel: 'Hadis',
    bookLabel: 'Kitab',
    gradeLabel: 'Takhrij / Darjat'
  },
  en: {
    loading: 'Loading content...',
    searchPlaceholder: 'Search hadith number or text...',
    noResults: 'No matching hadiths found.',
    hadithLabel: 'Hadith',
    bookLabel: 'Book',
    gradeLabel: 'Grading'
  },
  ar: {
    loading: 'جاري التحميل...',
    searchPlaceholder: 'ابحث برقم الحديث أو النص...',
    noResults: 'لم يتم العثور على أحاديث مطابقة.',
    hadithLabel: 'حديث',
    bookLabel: 'كتاب',
    gradeLabel: 'التخريج'
  }
};

const LANG_CYCLE = ['ms', 'en', 'ar'];

class TirmidhiReader {
  constructor() {
    const params = new URLSearchParams(window.location.search);
    this.lang = LANG_CYCLE.includes(params.get('lang')) ? params.get('lang') : 'ms';
    this.numbering = 'abdul_baqi';
    this.books = [];
    this.currentBook = params.get('book') ? Number(params.get('book')) : 0;
    this.highlightRef = params.get('hadith') || '';
    this.hadiths = [];
    this.searchIndex = [];
    this.query = '';

    this.bookSelector = document.getElementById('bookSelector');
    this.numberingSelector = document.getElementById('numberingSelector');
    this.themeToggle = document.getElementById('themeToggle');
    this.langToggle = document.getElementById('langToggle');
    this.searchInput = document.getElementById('hadithSearch');
    this.heroDesc = document.getElementById('heroDesc');
    this.contentView = document.getElementById('contentView');
  }

  async init() {
    this.bindEvents();
    this.applyLanguage();
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('./sw.js').catch(() => {});
    }
    try {
      const [booksRes, colRes, searchRes] = await Promise.all([
        fetch('./data/books.json'),
        fetch('./data/collection.json'),
        fetch('./data/search-index.json')
      ]);
      this.books = await booksRes.json();
      const collection = await colRes.json();
      this.searchIndex = await searchRes.json();
      if (this.heroDesc && collection?.total_hadiths) {
        this.heroDesc.textContent = `Maktabah Maftoohah — Jami' at-Tirmidhi (${collection.total_books} Kitab, ${collection.total_hadiths} Hadis)`;
      }
      this.renderBookSelector();
      await this.loadBook(this.currentBook, this.highlightRef);
    } catch (err) {
      this.contentView.innerHTML = `<p class="empty-state">${err.message}</p>`;
    }
  }

  bindEvents() {
    this.bookSelector?.addEventListener('change', (e) => {
      this.loadBook(Number(e.target.value));
    });
    this.numberingSelector?.addEventListener('change', (e) => {
      this.numbering = e.target.value;
      this.renderHadiths();
    });
    this.themeToggle?.addEventListener('click', () => {
      const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
      if (isDark) {
        document.documentElement.removeAttribute('data-theme');
      } else {
        document.documentElement.setAttribute('data-theme', 'dark');
      }
    });
    this.langToggle?.addEventListener('click', () => {
      const idx = LANG_CYCLE.indexOf(this.lang);
      this.lang = LANG_CYCLE[(idx + 1) % LANG_CYCLE.length];
      this.applyLanguage();
      this.renderBookSelector();
      this.renderHadiths();
    });
    this.searchInput?.addEventListener('input', (e) => {
      this.query = e.target.value.trim().toLowerCase();
      this.renderHadiths();
    });
  }

  applyLanguage() {
    const t = UI_STRINGS[this.lang] || UI_STRINGS.ms;
    document.documentElement.lang = this.lang;
    if (this.searchInput) {
      this.searchInput.placeholder = t.searchPlaceholder;
    }
  }

  renderBookSelector() {
    if (!this.bookSelector) return;
    this.bookSelector.innerHTML = this.books
      .map((b) => {
        const title = b.title?.[this.lang] || b.title?.en || `Book ${b.book_number}`;
        const selected = b.book_number === this.currentBook ? ' selected' : '';
        return `<option value="${b.book_number}"${selected}>${b.book_number}. ${title} (${b.hadith_count})</option>`;
      })
      .join('');
  }

  async loadBook(bookNumber, highlightRef = '') {
    this.currentBook = bookNumber;
    const padded = String(bookNumber).padStart(2, '0');
    const res = await fetch(`./data/hadiths/${padded}.json`);
    this.hadiths = await res.json();
    this.renderHadiths(highlightRef);
  }

  renderHadiths(highlightRef = '') {
    const t = UI_STRINGS[this.lang] || UI_STRINGS.ms;
    let list = this.hadiths;
    if (this.query) {
      list = this.searchIndex.filter((h) => {
        const numMatch = String(h.hadith_number).includes(this.query);
        const text = `${h.ar || ''} ${h.en || ''} ${h.ms || ''}`.toLowerCase();
        return numMatch || text.includes(this.query);
      });
    }
    if (!list.length) {
      this.contentView.innerHTML = `<p class="empty-state">${t.noResults}</p>`;
      return;
    }
    this.contentView.innerHTML = list
      .slice(0, 200)
      .map((h) => {
        const num = h.numbering?.[this.numbering] ?? h.hadith_number;
        const grade = h.grade_summary ? `<div class="hadith-grade">${t.gradeLabel}: ${h.grade_summary}</div>` : '';
        const msText = h.translation?.ms ? `<div class="hadith-translation-ms" lang="ms">${h.translation.ms}</div>` : '';
        const activeClass = highlightRef && String(h.hadith_number) === String(highlightRef) ? ' highlight' : '';
        return `
          <article class="hadith-card${activeClass}" id="h-${h.hadith_number}">
            <div class="hadith-meta">${t.hadithLabel} #${num} · ${t.bookLabel} ${h.book_number}</div>
            <div class="hadith-arabic" dir="rtl" lang="ar">${h.arabic || h.ar || ''}</div>
            <div class="hadith-translation" lang="en">${h.translation?.en || h.en || ''}</div>
            ${msText}
            ${grade}
          </article>
        `;
      })
      .join('');
    if (highlightRef) {
      document.getElementById(`h-${highlightRef}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }
}

const reader = new TirmidhiReader();
reader.init();
