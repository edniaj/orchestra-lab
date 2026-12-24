/* The theme belongs to this page. A fresh load starts in Night. */
{
  const choices = document.querySelectorAll('.theme-switch button[data-theme-choice]');
  for (const choice of choices) {
    choice.addEventListener('click', () => {
      document.documentElement.dataset.theme = choice.dataset.themeChoice;
      for (const button of choices) {
        button.setAttribute('aria-pressed', String(button === choice));
      }
    });
  }
}
