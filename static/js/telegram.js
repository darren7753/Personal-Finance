/* Made from ui/telegram.ts by "npm run build". Change that file, not this one. */ // Runs only when the site is open inside Telegram (Mini App): fills the screen and matches Telegram's bars to the page.
(() => {
  const tg = window.Telegram && Telegram.WebApp; if (!tg) return;
  tg.ready(); tg.expand();
  if (tg.isVersionAtLeast('6.1')) { tg.setHeaderColor('#eef1f9'); tg.setBackgroundColor('#eef1f9'); }
  if (tg.isVersionAtLeast('7.7')) tg.disableVerticalSwipes();   // scrolling the page must not pull the app closed
})();
