// O login volta à mesma tela, preservando o cliente e sem reutilizar o verificador.
async function entrarGoogle(botao, avisar) {
  botao.disabled = true;
  try {
    const destino = new URL(location.pathname, location.origin);
    if (/^\/central-agencia(?:\.html)?\/?$/.test(location.pathname)) {
      destino.pathname = '/retorno-google';
    }
    const params = new URLSearchParams(location.search);
    for (const key of ['c', 'cliente']) {
      if (destino.pathname !== '/retorno-google' && params.has(key)) destino.searchParams.set(key, params.get(key));
    }
    const {error} = await window.gio.auth.signInWithOAuth({
      provider: 'google', options: {redirectTo: destino.href}
    });
    if (error) throw error;
  } catch {
    avisar('Não foi possível entrar pelo Google. Atualize a página e tente novamente.');
  } finally {
    botao.disabled = false;
  }
}
