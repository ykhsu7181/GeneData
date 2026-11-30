export const topNavItems = [
  {
    key: 'home',
    labelKey: 'nav.home',
    path: '/dashboard'
  },
  {
    key: 'tools',
    labelKey: 'nav.codonw',
    path: '/tools/codonw'
  }
]

const pathAliasMap = {
  '/': '/dashboard'
}

const groupMatchers = {
  home: ['/dashboard'],
  tools: ['/tools/codonw']
}

export const normalizeTopNavPath = (path = '') => pathAliasMap[path] || path

export const getTopNavActiveGroup = (path = '') => {
  const normalizedPath = normalizeTopNavPath(path)

  return (
    Object.entries(groupMatchers).find(([, paths]) =>
      paths.some((matcherPath) => normalizedPath === matcherPath || normalizedPath.startsWith(`${matcherPath}/`))
    )?.[0] || null
  )
}

export const isTopNavGroupActive = (groupKey, path = '') => getTopNavActiveGroup(path) === groupKey
