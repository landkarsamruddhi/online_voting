document.addEventListener('DOMContentLoaded', function() {
  const refreshBtn = document.getElementById('refreshResults');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', async () => {
      try {
        const res = await fetch('/api/results');
        const data = await res.json();
        const wrap = document.getElementById('results');
        let html = '';
        let total = 0;
        data.forEach(r => { total += (r.votes || 0); });
        const totalEl = document.getElementById('totalVotes');
        if (totalEl) totalEl.textContent = total;
        data.forEach(r => {
          html += `<div class="d-flex justify-content-between mb-1">
            <span>${r.name} <small class="text-muted">(${r.party || 'Independent'})</small></span>
            <span class="badge bg-primary rounded-pill">${r.votes || 0}</span>
          </div>`;
        });
        wrap.innerHTML = html || '<div class="text-muted">No data.</div>';
      } catch(e) {
        console.error(e);
      }
    });
  }
});
