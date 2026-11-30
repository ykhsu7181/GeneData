<template>
  <header class="top-nav">
    <div class="top-nav-inner">
      <button class="brand" type="button" :aria-label="$t('common.goHome')" @click="goTo('/dashboard')">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 64 64">
            <defs>
              <linearGradient id="top-nav-leaf-gradient" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stop-color="#0c9b73" />
                <stop offset="1" stop-color="#1e6fe0" />
              </linearGradient>
            </defs>
            <path d="M51 7C33 8 17 16 11 31c-5 12-1 22 7 27 8-22 20-34 33-51Z" fill="url(#top-nav-leaf-gradient)" />
            <path d="M16 52C24 35 34 24 48 14" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" />
          </svg>
        </span>
        <span class="brand-copy">
          <strong>GeneData</strong>
          <small>{{ $t('page.home.subtitle') }}</small>
        </span>
      </button>

      <nav class="nav-links" aria-label="Primary navigation">
        <button
          v-for="item in topNavItems"
          :key="item.key"
          type="button"
          :class="['nav-link', { 'is-active': isGroupActive(item.key) }]"
          @click="goTo(item.path)"
        >
          {{ $t(item.labelKey) }}
        </button>
      </nav>

      <el-dropdown @command="emitLanguageChange">
        <button type="button" class="language-button">
          <el-icon><Platform /></el-icon>
          <span>{{ currentLanguageLabel }}</span>
        </button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="zh">中文</el-dropdown-item>
            <el-dropdown-item command="en">English</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </header>
</template>

<script>
import { computed } from 'vue'
import { Platform } from '@element-plus/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import { getTopNavActiveGroup, topNavItems } from '../config/topNavConfig.mjs'

export default {
  name: 'TopNavBar',
  components: { Platform },
  props: {
    currentLanguage: {
      type: String,
      default: 'zh'
    }
  },
  emits: ['language-change'],
  setup(props, { emit }) {
    const route = useRoute()
    const router = useRouter()
    const currentLanguageLabel = computed(() => (props.currentLanguage === 'zh' ? '中文' : 'English'))
    const activeGroupKey = computed(() => getTopNavActiveGroup(route.path))
    const isGroupActive = (groupKey) => activeGroupKey.value === groupKey
    const goTo = (path) => {
      const target = router.resolve(path)
      if (route.fullPath !== target.fullPath) router.push(path)
    }

    return {
      topNavItems,
      currentLanguageLabel,
      isGroupActive,
      goTo,
      emitLanguageChange: (language) => emit('language-change', language)
    }
  }
}
</script>

<style scoped>
.top-nav {
  position: fixed;
  inset: 0 0 auto;
  z-index: 120;
  height: 76px;
  padding: 0 22px;
  border-bottom: 1px solid #e2ebf4;
  background: rgba(255, 255, 255, 0.97);
  box-shadow: 0 8px 24px rgba(22, 55, 94, 0.06);
  backdrop-filter: blur(14px);
}

.top-nav-inner {
  width: min(1400px, 100%);
  height: 100%;
  margin: 0 auto;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 24px;
}

.brand,
.nav-link,
.language-button {
  border: 0;
  font: inherit;
  cursor: pointer;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 0;
  background: transparent;
  color: #0c2346;
  text-align: left;
}

.brand-mark {
  width: 40px;
  height: 40px;
}

.brand-mark svg {
  display: block;
  width: 100%;
  height: 100%;
}

.brand-copy {
  display: flex;
  flex-direction: column;
}

.brand-copy strong {
  font-size: 24px;
  line-height: 1;
}

.brand-copy small {
  margin-top: 4px;
  color: #506887;
  font-size: 11px;
}

.nav-links {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  min-width: 0;
  overflow-x: auto;
}

.nav-link {
  position: relative;
  min-height: 44px;
  padding: 11px 13px;
  border-radius: 8px;
  background: transparent;
  color: #29415f;
  font-size: 14px;
  font-weight: 700;
  white-space: nowrap;
}

.nav-link:hover,
.nav-link:focus-visible,
.nav-link.is-active {
  color: #0d65d1;
  background: #f2f7fd;
}

.nav-link.is-active::after {
  content: '';
  position: absolute;
  right: 13px;
  bottom: -14px;
  left: 13px;
  height: 2px;
  background: #1677e8;
}

.language-button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 40px;
  padding: 9px 12px;
  border: 1px solid #d3e0ed;
  border-radius: 9px;
  background: #fff;
  color: #29415f;
  font-weight: 700;
}

@media (max-width: 720px) {
  .top-nav {
    height: 68px;
    padding: 0 12px;
  }

  .top-nav-inner {
    gap: 10px;
  }

  .brand-copy small,
  .language-button span {
    display: none;
  }

  .brand-mark {
    width: 34px;
    height: 34px;
  }

  .brand-copy strong {
    font-size: 19px;
  }

  .nav-link {
    padding: 9px;
    font-size: 13px;
  }

  .language-button {
    min-width: 40px;
    justify-content: center;
    padding: 9px;
  }
}
</style>
