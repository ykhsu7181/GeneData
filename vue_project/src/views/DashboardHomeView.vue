<template>
  <section class="transition-home">
    <div class="transition-card">
      <span class="transition-kicker">GeneData</span>
      <h1>{{ $t('page.transition.title') }}</h1>
      <p>{{ $t('page.transition.description') }}</p>
      <router-link to="/tools/codonw">{{ $t('page.transition.codonwToolLink') }}</router-link>
    </div>
  </section>
</template>

<style scoped>
.transition-home {
  min-height: calc(100vh - 76px);
  display: grid;
  place-items: center;
  padding: 32px;
  background: linear-gradient(180deg, #edf6ff 0%, #f8fbff 100%);
}

.transition-card {
  width: min(720px, 100%);
  padding: 48px;
  border: 1px solid #d8e6f3;
  border-radius: 20px;
  background: #fff;
  box-shadow: 0 20px 48px rgba(31, 76, 124, 0.1);
  text-align: center;
}

.transition-kicker {
  color: #1268cc;
  font-size: 0.88rem;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

h1 {
  margin: 14px 0;
  color: #102a47;
  font-size: clamp(2rem, 5vw, 3rem);
}

p {
  max-width: 600px;
  margin: 0 auto 28px;
  color: #526d8b;
  font-size: 1.05rem;
  line-height: 1.8;
}

a {
  display: inline-flex;
  padding: 11px 18px;
  border-radius: 9px;
  background: #1268cc;
  color: #fff;
  font-weight: 750;
}

a:hover,
a:focus-visible {
  background: #0958ad;
}

@media (max-width: 680px) {
  .transition-home {
    padding: 20px;
  }

  .transition-card {
    padding: 34px 22px;
  }
}
</style>
