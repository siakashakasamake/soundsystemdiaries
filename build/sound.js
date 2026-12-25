/* Pagina di un sound: menu, galleria, foto intera, condividi. Senza questo file la pagina si legge lo stesso. */
(function(){
  function $(s, r){ return (r || document).querySelector(s); }
  function tutti(s, f, r){ Array.prototype.forEach.call((r || document).querySelectorAll(s), f); }
  var ham = $('#hamburgerBtn'), menu = $('#mobileMenu'), head = $('#siteHeader'), anno = $('#year');
  if(ham && menu) ham.addEventListener('click', function(){ ham.classList.toggle('open'); menu.classList.toggle('open'); });
  if(menu) tutti('a', function(a){ a.addEventListener('click', function(){ ham.classList.remove('open'); menu.classList.remove('open'); }); }, menu);
  if(head) window.addEventListener('scroll', function(){ head.classList.toggle('scrolled', window.pageYOffset > 20); }, {passive:true});
  if(anno) anno.textContent = '© ' + new Date().getFullYear() + ' Sound System Diaries';

  // gli eventi già passati spariscono da soli, anche se il sito non viene ripubblicato
  var oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  tutti('.related-card[data-date]', function(c){ if(new Date(c.getAttribute('data-date') + 'T23:59:59') < oggi) c.parentNode.removeChild(c); });
  tutti('.related-section', function(s){ if(!$('.related-card', s)) s.parentNode.removeChild(s); });

  var box = $('#sdFoto'), foto = [], cur = 0;
  try { foto = JSON.parse(box ? box.textContent : '[]'); } catch(e) {}
  var quadro = $('.sd3-photo');
  function mostra(i){
    if(foto.length < 2) return;
    cur = (i + foto.length) % foto.length;
    $('img', quadro).src = foto[cur][0];
    quadro.style.setProperty('--sdbg', 'url(' + foto[cur][2] + ')');
    var n = $('.sd3-count'); if(n) n.textContent = (cur + 1) + ' / ' + foto.length;
    tutti('.sd3-thumbs button', function(b){ b.classList.toggle('on', Array.prototype.indexOf.call(b.parentNode.children, b) === cur); });
    var c = $('#sdCredit'); if(c){ c.innerHTML = foto[cur][3]; c.hidden = !foto[cur][3]; }
  }
  function dito(nodo, vai){
    var x0 = null;
    nodo.addEventListener('touchstart', function(e){ x0 = e.touches[0].clientX; }, {passive:true});
    nodo.addEventListener('touchend', function(e){ if(x0 === null) return; var d = e.changedTouches[0].clientX - x0; x0 = null; if(Math.abs(d) > 40) vai(d < 0 ? 1 : -1); });
  }
  tutti('.sd3-thumbs button', function(b){ b.addEventListener('click', function(){ mostra(Array.prototype.indexOf.call(b.parentNode.children, b)); }); });
  if(quadro && foto.length > 1){
    $('.sd3-pnav.p', quadro).addEventListener('click', function(){ mostra(cur - 1); });
    $('.sd3-pnav.n', quadro).addEventListener('click', function(){ mostra(cur + 1); });
    dito(quadro, function(d){ mostra(cur + d); });
  }
  var zoom = $('#sdZoom');
  if(zoom) zoom.addEventListener('click', function(){
    var lb = document.createElement('div'), im = document.createElement('img');
    lb.className = 'sd3-lightbox'; im.src = foto[cur][1]; im.alt = $('h1') ? $('h1').textContent : ''; lb.appendChild(im);
    lb.insertAdjacentHTML('beforeend', '<button type="button" aria-label="Chiudi">✕</button>' + (foto.length > 1 ? '<button type="button" class="sd3-pnav p" aria-label="Foto precedente">‹</button><button type="button" class="sd3-pnav n" aria-label="Foto successiva">›</button>' : ''));
    function vai(d){ mostra(cur + d); im.src = foto[cur][1]; }
    function chiudi(){ if(lb.parentNode) lb.parentNode.removeChild(lb); document.body.style.overflow = ''; document.removeEventListener('keydown', tasto); }
    function tasto(e){ if(e.key === 'Escape') chiudi(); else if(foto.length > 1 && e.key === 'ArrowLeft') vai(-1); else if(foto.length > 1 && e.key === 'ArrowRight') vai(1); }
    lb.addEventListener('click', function(e){ var c = e.target.classList; if(c.contains('sd3-pnav')) vai(c.contains('p') ? -1 : 1); else chiudi(); });
    if(foto.length > 1) dito(lb, vai);
    document.addEventListener('keydown', tasto);
    document.body.appendChild(lb); document.body.style.overflow = 'hidden';
  });
  var con = $('#sdShare');
  if(con) con.addEventListener('click', function(){
    var url = con.getAttribute('data-url');
    if(navigator.share){ navigator.share({title: con.getAttribute('data-nome') + ' — Sound System Diaries', url: url}).catch(function(){}); return; }
    if(navigator.clipboard) navigator.clipboard.writeText(url).then(function(){ con.textContent = 'Link copiato'; }).catch(function(){ window.prompt('Copia il link:', url); });
    else window.prompt('Copia il link:', url);
  });
})();
