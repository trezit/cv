// Version courte par défaut, version longue avec le bouton ou ?version=longue
// (le PDF complet est imprimé avec ce paramètre). Chargé dans <head> : la classe
// est posée avant l'affichage, il n'y a donc pas de saut de mise en page.
{
  const racine = document.documentElement;
  let longue = new URLSearchParams(location.search).get('version') === 'longue';
  racine.classList.toggle('longue', longue);

  const appliquer = () => {
    racine.classList.toggle('longue', longue);
    for (const b of document.querySelectorAll('[data-version]')) {
      b.setAttribute('aria-pressed', String((b.dataset.version === 'longue') === longue));
    }
    const pdf = document.getElementById('pdf');
    if (pdf) pdf.href = longue ? pdf.dataset.longue : pdf.dataset.courte;
  };

  document.addEventListener('DOMContentLoaded', () => {
    for (const b of document.querySelectorAll('[data-version]')) {
      b.addEventListener('click', () => {
        longue = b.dataset.version === 'longue';
        appliquer();
        try {
          const u = new URL(location.href);
          if (longue) u.searchParams.set('version', 'longue');
          else u.searchParams.delete('version');
          history.replaceState(null, '', u);
        } catch (e) { /* fichier local : l'adresse ne change pas, la page si */ }
      });
    }
    for (const g of document.querySelectorAll('.bascule')) g.hidden = false;
    appliquer();
  });
}
