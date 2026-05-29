/* Japanese Dictation Trainer — frontend */

const $ = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => [...ctx.querySelectorAll(sel)];

// ---------------------------------------------------------------------------
// Routing
// ---------------------------------------------------------------------------

const views = {
  decks: $('#view-decks'),
  'deck-detail': $('#view-deck-detail'),
  ingest: $('#view-ingest'),
  practice: $('#view-practice'),
  review: $('#view-review'),
};

let currentView = 'decks';

function showView(name) {
  Object.entries(views).forEach(([k, el]) => {
    el.classList.toggle('hidden', k !== name);
  });
  $$('nav button').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.view === name);
  });
  currentView = name;
}

$$('nav button').forEach(btn => {
  btn.addEventListener('click', () => {
    const v = btn.dataset.view;
    if (v === 'decks') loadDecks();
    else if (v === 'review') loadReview();
    showView(v);
  });
});

// ---------------------------------------------------------------------------
// API helpers
// ---------------------------------------------------------------------------

async function api(method, path, body) {
  const opts = { method, headers: {} };
  if (body) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  const res = await fetch('/api' + path, opts);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status}: ${text}`);
  }
  return res.json();
}

// ---------------------------------------------------------------------------
// Decks view
// ---------------------------------------------------------------------------

async function loadDecks() {
  const list = $('#deck-list');
  list.innerHTML = '<p class="muted">Loading…</p>';
  try {
    const decks = await api('GET', '/decks');
    if (!decks.length) {
      list.innerHTML = '<p class="muted">No decks yet. Use "+ Ingest" to add one.</p>';
      return;
    }
    list.innerHTML = '';
    decks.forEach(deck => {
      const el = document.createElement('div');
      el.className = 'card';
      el.innerHTML = `
        <strong>${escHtml(deck.name)}</strong>
        <div class="deck-meta">${deck.sentence_count} sentences · ${deck.created_at.slice(0, 10)}</div>
      `;
      el.addEventListener('click', () => openDeck(deck.id));
      list.appendChild(el);
    });
  } catch (e) {
    list.innerHTML = `<p class="muted">Error: ${escHtml(e.message)}</p>`;
  }
}

// ---------------------------------------------------------------------------
// Deck detail view
// ---------------------------------------------------------------------------

let currentDeckId = null;

async function openDeck(deckId) {
  currentDeckId = deckId;
  showView('deck-detail');
  $('#deck-detail-name').textContent = 'Loading…';
  $('#sentence-list').innerHTML = '';
  try {
    const deck = await api('GET', `/decks/${deckId}`);
    $('#deck-detail-name').textContent = deck.name;
    $('#deck-detail-meta').textContent =
      `${deck.sentences.length} sentences · ${deck.created_at.slice(0, 10)} · ${deck.source}`;

    const list = $('#sentence-list');
    deck.sentences.forEach((s, i) => {
      const el = document.createElement('div');
      el.className = 'card';
      el.style.cursor = 'default';
      el.innerHTML = `
        <span class="sentence-index">${i + 1}</span>
        <span style="margin-left:8px">${escHtml(s.text)}</span>
        <span class="muted" style="float:right">${fmtTime(s.start)}–${fmtTime(s.end)}</span>
      `;
      list.appendChild(el);
    });
  } catch (e) {
    $('#deck-detail-name').textContent = 'Error';
    $('#deck-detail-meta').textContent = e.message;
  }
}

$('#btn-back-decks').addEventListener('click', () => {
  loadDecks();
  showView('decks');
});

$('#btn-start-practice').addEventListener('click', () => {
  if (currentDeckId) startPractice(currentDeckId);
});

// ---------------------------------------------------------------------------
// Ingest view
// ---------------------------------------------------------------------------

let pollTimer = null;
let currentJobId = null;
let currentJobDeckId = null;

$('#btn-ingest').addEventListener('click', async () => {
  const source = $('#ingest-source').value.trim();
  if (!source) return;
  const name = $('#ingest-name').value.trim() || null;
  $('#btn-ingest').disabled = true;
  try {
    const job = await api('POST', '/ingest', { source, name });
    currentJobId = job.job_id;
    currentJobDeckId = null;
    showJobStatus(job.status, null, null);
    startPolling(job.job_id);
  } catch (e) {
    alert('Ingest failed: ' + e.message);
  } finally {
    $('#btn-ingest').disabled = false;
  }
});

function showJobStatus(status, deckId, error) {
  const statusDiv = $('#ingest-job-status');
  statusDiv.classList.remove('hidden');
  const badge = $('#job-status-badge');
  badge.textContent = status;
  badge.className = 'status-badge status-' + status;
  $('#job-status-label').textContent = 'Job status:';
  $('#job-error').textContent = error || '';
  const doneActions = $('#job-done-actions');
  if (status === 'done' && deckId) {
    doneActions.classList.remove('hidden');
    currentJobDeckId = deckId;
  } else {
    doneActions.classList.add('hidden');
  }
}

$('#btn-go-to-deck').addEventListener('click', () => {
  if (currentJobDeckId) openDeck(currentJobDeckId);
  showView('deck-detail');
});

function startPolling(jobId) {
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(async () => {
    try {
      const job = await api('GET', `/jobs/${jobId}`);
      showJobStatus(job.status, job.deck_id, job.error);
      if (job.status === 'done' || job.status === 'error') {
        clearInterval(pollTimer);
        pollTimer = null;
      }
    } catch (e) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }, 2000);
}

// ---------------------------------------------------------------------------
// Practice view
// ---------------------------------------------------------------------------

let practiceQueue = [];   // array of sentence objects {id, idx, start, end}
let practiceIndex = 0;
let practiceAudioSrc = null;
let practiceAudio = null;
let loopTimer = null;
let practiceDeckId = null;

function fmtTime(sec) {
  const m = Math.floor(sec / 60);
  const s = (sec % 60).toFixed(1).padStart(4, '0');
  return `${m}:${s}`;
}

async function startPractice(deckId) {
  practiceDeckId = deckId;
  showView('practice');
  practiceIndex = 0;
  practiceQueue = [];
  practiceAudio = $('#practice-audio');

  try {
    const sentences = await api('GET', `/practice/${deckId}`);
    practiceQueue = sentences;
    practiceAudioSrc = `/audio/${deckId}`;
    loadPracticeSentence();
  } catch (e) {
    alert('Failed to load practice: ' + e.message);
  }
}

function loadPracticeSentence() {
  stopLoop();
  if (practiceIndex >= practiceQueue.length) {
    showPracticeComplete();
    return;
  }

  const s = practiceQueue[practiceIndex];
  updateProgress();

  $('#practice-input').value = '';
  $('#practice-input').disabled = false;
  $('#practice-result').classList.add('hidden');
  $('#reference-output').classList.add('hidden');
  $('#practice-input-area').classList.remove('hidden');

  startLoop(s);
}

function startLoop(s) {
  const audio = practiceAudio;
  audio.src = `/audio/${practiceDeckId}`;
  audio.currentTime = s.start;

  function onTimeUpdate() {
    if (audio.currentTime >= s.end) {
      audio.currentTime = s.start;
    }
  }

  audio.removeEventListener('timeupdate', onTimeUpdate);
  audio.addEventListener('timeupdate', onTimeUpdate);

  // store so we can remove on next sentence
  audio._loopHandler = onTimeUpdate;
  audio.play().catch(() => {});
}

function stopLoop() {
  const audio = practiceAudio;
  if (!audio) return;
  if (audio._loopHandler) {
    audio.removeEventListener('timeupdate', audio._loopHandler);
    audio._loopHandler = null;
  }
  audio.pause();
}

$('#btn-replay').addEventListener('click', () => {
  if (!practiceQueue[practiceIndex]) return;
  stopLoop();
  startLoop(practiceQueue[practiceIndex]);
});

$('#btn-submit-attempt').addEventListener('click', submitAttempt);
$('#practice-input').addEventListener('keydown', e => {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) submitAttempt();
});

async function submitAttempt() {
  const s = practiceQueue[practiceIndex];
  if (!s) return;
  const userText = $('#practice-input').value;
  stopLoop();

  try {
    const result = await api('POST', '/attempt', {
      sentence_id: s.id,
      user_text: userText,
    });
    showResult(result);
  } catch (e) {
    alert('Error submitting: ' + e.message);
  }
}

function showResult(result) {
  $('#practice-input-area').classList.add('hidden');
  $('#practice-result').classList.remove('hidden');

  const label = $('#result-label');
  if (result.correct) {
    label.textContent = 'Correct!';
    label.className = 'result-correct';
  } else {
    label.textContent = 'Incorrect';
    label.className = 'result-wrong';
  }

  renderDiff(result.diff);
}

function renderDiff(spans) {
  const box = $('#diff-output');
  box.innerHTML = '';
  spans.forEach(span => {
    if (span.tag === 'equal') {
      box.appendChild(makeSpan('diff-equal', span.ref));
    } else if (span.tag === 'delete') {
      box.appendChild(makeSpan('diff-delete', span.ref));
    } else if (span.tag === 'insert') {
      box.appendChild(makeSpan('diff-insert', span.hyp));
    } else if (span.tag === 'replace') {
      if (span.ref) box.appendChild(makeSpan('diff-replace-ref', span.ref));
      if (span.hyp) box.appendChild(makeSpan('diff-replace-hyp', span.hyp));
    }
  });
}

function makeSpan(cls, text) {
  const el = document.createElement('span');
  el.className = cls;
  el.textContent = text;
  return el;
}

$('#btn-reveal').addEventListener('click', async () => {
  const s = practiceQueue[practiceIndex];
  if (!s) return;
  // we re-fetch via the attempt endpoint — but we need the reference from last result
  // it was already returned; store it
  const refBox = $('#reference-output');
  refBox.classList.remove('hidden');
  // reference text is already shown in diff for deletes; fetch directly
  try {
    const deck = await api('GET', `/decks/${practiceDeckId}`);
    const sentence = deck.sentences.find(x => x.id === s.id);
    if (sentence) refBox.textContent = sentence.text;
  } catch (_) {}
});

$('#btn-next').addEventListener('click', () => {
  practiceIndex++;
  loadPracticeSentence();
});

$('#btn-skip').addEventListener('click', () => {
  practiceIndex++;
  loadPracticeSentence();
});

function updateProgress() {
  const total = practiceQueue.length;
  const pct = total ? (practiceIndex / total * 100) : 0;
  $('#practice-progress').style.width = pct + '%';
  $('#practice-counter').textContent =
    `${practiceIndex + 1} / ${total}`;
}

function showPracticeComplete() {
  showView('deck-detail');
  openDeck(practiceDeckId);
}

$('#btn-back-deck').addEventListener('click', () => {
  stopLoop();
  openDeck(practiceDeckId);
  showView('deck-detail');
});

// ---------------------------------------------------------------------------
// Review view
// ---------------------------------------------------------------------------

async function loadReview() {
  const list = $('#review-list');
  list.innerHTML = '<p class="muted">Loading…</p>';
  $('#review-empty').classList.add('hidden');
  try {
    const items = await api('GET', '/review');
    list.innerHTML = '';
    if (!items.length) {
      $('#review-empty').classList.remove('hidden');
      return;
    }
    items.forEach(item => {
      const el = document.createElement('div');
      el.className = 'card';
      el.innerHTML = `
        <span class="muted">Deck ${item.deck_id} · sentence ${item.idx + 1}</span>
        <span class="muted" style="float:right">due ${item.due.slice(0, 16)}</span><br>
        <span class="muted">interval ${item.interval_days.toFixed(1)}d</span>
      `;
      el.style.cursor = 'pointer';
      el.addEventListener('click', () => {
        // jump to deck practice, positioning at this sentence
        practiceDeckId = item.deck_id;
        startPracticeFromSentence(item.deck_id, item.sentence_id);
      });
      list.appendChild(el);
    });
  } catch (e) {
    list.innerHTML = `<p class="muted">Error: ${escHtml(e.message)}</p>`;
  }
}

async function startPracticeFromSentence(deckId, sentenceId) {
  practiceDeckId = deckId;
  showView('practice');
  practiceIndex = 0;
  try {
    const sentences = await api('GET', `/practice/${deckId}`);
    // put the target sentence first, then the rest
    const targetIdx = sentences.findIndex(s => s.id === sentenceId);
    if (targetIdx > 0) {
      const [target] = sentences.splice(targetIdx, 1);
      sentences.unshift(target);
    }
    practiceQueue = sentences;
    practiceAudioSrc = `/audio/${deckId}`;
    loadPracticeSentence();
  } catch (e) {
    alert('Failed to load practice: ' + e.message);
  }
}

// ---------------------------------------------------------------------------
// Utilities
// ---------------------------------------------------------------------------

function escHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ---------------------------------------------------------------------------
// Boot
// ---------------------------------------------------------------------------

loadDecks();
