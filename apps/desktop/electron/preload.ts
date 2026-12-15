import { contextBridge, ipcRenderer, webFrame, webUtils } from 'electron'

import type { DesktopProfileRoute } from './desktop-profile'
import type { HudModifierApi, HudModifierStatus } from './hud-modifier-types'
import { customWindowControlsEnabled } from './window-controls'

// Which translucency the OS can back. Asked synchronously because the renderer
// needs it before its first paint, and answered by main because deciding it
// needs `os.release()` — a sandboxed preload may only require electron, events,
// timers and url, so importing node:os here throws before contextBridge runs
// and takes the ENTIRE bridge down with it (window.raphaelDesktop undefined =>
// "Desktop IPC bridge is unavailable"). No reply means no glass, which degrades
// to an ordinary opaque window rather than a page thinned over nothing.
const translucencySupport = ipcRenderer.sendSync('raphael:translucency:support')
const hudWindowing = ipcRenderer.sendSync('raphael:hud:windowing')
const hudNativeDrag = hudWindowing?.nativeDrag === true

const launchFlags: { localModels?: boolean; assumeFreshInstall?: boolean } | undefined =
  ipcRenderer.sendSync('raphael:feature-flags')

// Local, sanitized skin payload for the first renderer theme paint. This does
// not wait on `gateway.ready`, so an unreachable remote primary cannot force
// the built-in palette over the skin configured on this machine.
const localSkin = ipcRenderer.sendSync('raphael:skin:local')

// This machine's UI preferences store (#145213), read before the first paint so
// a preference set in another window or in this machine's Webapp paints at once.
const uiPreferencesSnapshot = ipcRenderer.sendSync('raphael:ui-preferences:snapshot')

import { unwrapExpectedNotFound } from './api-expected-404'

contextBridge.exposeInMainWorld('raphaelDesktop', {
  glassSupported: translucencySupport?.glass === true,
  translucencySupported: translucencySupport?.translucency === true,
  // Launch-flag fact: the app was started with --local, so the renderer may
  // show the local-models surfaces. Static for the window's lifetime.
  localModelsEnabled: launchFlags?.localModels === true,
  // Dev-only launch fact: an unpackaged app started with --fresh-install, so
  // onboarding treats this launch as a fresh install. Always false when packaged.
  assumeFreshInstall: launchFlags?.assumeFreshInstall === true,
  localSkin: localSkin && typeof localSkin === 'object' ? localSkin : null,
  uiPreferences: {
    snapshot: uiPreferencesSnapshot && typeof uiPreferencesSnapshot === 'object' ? uiPreferencesSnapshot : null,
    read: () => ipcRenderer.invoke('raphael:ui-preferences:read'),
    write: payload => ipcRenderer.invoke('raphael:ui-preferences:write', payload),
    onChanged: callback => {
      const listener = (_event, snapshot) => callback(snapshot)
      ipcRenderer.on('raphael:ui-preferences:changed', listener)

      return () => ipcRenderer.removeListener('raphael:ui-preferences:changed', listener)
    }
  },
  getConnection: (profile, opts) => ipcRenderer.invoke('raphael:connection', profile, opts),
  // Loopback origin that hosts YouTube's player for the file:// renderer.
  getEmbedHostOrigin: () => ipcRenderer.invoke('raphael:embed-host:origin'),
  // Registry-scoped backend resolution: { connectionId, profile } → descriptor.
  getConnectionFor: payload => ipcRenderer.invoke('raphael:connection:for', payload),
  getProfileRoutes: profiles => ipcRenderer.invoke('raphael:plugin-profile-routes', profiles),
  revalidateConnection: () => ipcRenderer.invoke('raphael:connection:revalidate'),
  getGatewayWsUrl: profile => ipcRenderer.invoke('raphael:gateway:ws-url', profile),
  // Registry-scoped fresh WS URL: { connectionId, profile } → result shape of
  // getGatewayWsUrl, minted against that connection's backend.
  getGatewayWsUrlFor: payload => ipcRenderer.invoke('raphael:gateway:ws-url-for', payload),
  // { connectionId, profile, pluginId, path } → one-use local plugin socket URL, null, or { refused: 'permission' }.
  getPluginWsUrl: payload => ipcRenderer.invoke('raphael:plugin:ws-url', payload),
  // Union agent roster across every registered connection.
  getAgentRoster: () => ipcRenderer.invoke('raphael:agents:roster'),
  openSessionWindow: (sessionId, opts) => ipcRenderer.invoke('raphael:window:openSession', sessionId, opts),
  openSessionInTerminal: (sessionId, opts) => ipcRenderer.invoke('raphael:window:openInTerminal', sessionId, opts),
  openWindow: (options?: DesktopProfileRoute) => ipcRenderer.invoke('raphael:window:openInstance', options),
  openBrowserWindow: tabId => ipcRenderer.invoke('raphael:window:openBrowser', tabId),
  windowRelay: {
    send: payload => ipcRenderer.send('raphael:window:relay', payload),
    onMessage: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:window:relay', listener)

      return () => ipcRenderer.removeListener('raphael:window:relay', listener)
    }
  },
  onBrowserPopoutClosed: callback => {
    const listener = (_event, tabId) => callback(tabId)
    ipcRenderer.on('raphael:browser-popout:closed', listener)

    return () => ipcRenderer.removeListener('raphael:browser-popout:closed', listener)
  },
  claimAmbientCue: key => ipcRenderer.invoke('raphael:ambient:claim', key),
  windowControls: {
    custom: customWindowControlsEnabled(),
    minimize: () => ipcRenderer.send('raphael:window-control', 'minimize'),
    toggleMaximize: () => ipcRenderer.send('raphael:window-control', 'toggle-maximize'),
    close: () => ipcRenderer.send('raphael:window-control', 'close')
  },
  wakeIndicator: {
    getState: () => ipcRenderer.invoke('raphael:wake-indicator:get'),
    setState: state => ipcRenderer.send('raphael:wake-indicator:set', state),
    onState: callback => {
      const listener = (_event, state) => callback(state)
      ipcRenderer.on('raphael:wake-indicator:state', listener)

      return () => ipcRenderer.removeListener('raphael:wake-indicator:state', listener)
    }
  },
  chatOnboarding: {
    size: mode => ipcRenderer.send('raphael:window:size', mode)
  },
  petOverlay: {
    // Main renderer → main process: window lifecycle + drag. `request` is
    // `{ bounds, screen }`; resolves with the screen bounds it actually used.
    open: request => ipcRenderer.invoke('raphael:pet-overlay:open', request),
    close: () => ipcRenderer.invoke('raphael:pet-overlay:close'),
    setBounds: bounds => ipcRenderer.send('raphael:pet-overlay:set-bounds', bounds),
    setIgnoreMouse: ignore => ipcRenderer.send('raphael:pet-overlay:ignore-mouse', ignore),
    // Flip the overlay focusable (and focus it) while the composer needs keys.
    setFocusable: focusable => ipcRenderer.send('raphael:pet-overlay:set-focusable', focusable),
    // Main renderer → overlay (forwarded by main): push the latest pet state.
    pushState: payload => ipcRenderer.send('raphael:pet-overlay:state', payload),
    // Overlay → main renderer (forwarded by main): pop back in / composer submit.
    control: payload => ipcRenderer.send('raphael:pet-overlay:control', payload),
    // Overlay subscribes to state pushes.
    onState: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:pet-overlay:state', listener)

      return () => ipcRenderer.removeListener('raphael:pet-overlay:state', listener)
    },
    // Main renderer subscribes to overlay control messages.
    onControl: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:pet-overlay:control', listener)

      return () => ipcRenderer.removeListener('raphael:pet-overlay:control', listener)
    }
  },
  // HUD mode: the chrome-free floating chat. A full app renderer (own gateway)
  // sized as a floating bar, so it mounts the real composer. Main owns the
  // window; `onChanged` keeps every window's toggle truthful.
  hud: {
    nativeDrag: hudNativeDrag,
    windowing: {
      clientPlacement: hudWindowing?.clientPlacement !== false,
      controlDrag: hudWindowing?.controlDrag === true,
      nativeDrag: hudNativeDrag,
      solid: hudWindowing?.solid === true,
      workspaceTransfer: hudWindowing?.workspaceTransfer === true
    },
    open: request => ipcRenderer.invoke('raphael:hud:open', request),
    close: () => ipcRenderer.invoke('raphael:hud:close'),
    setIgnoreMouse: ignore => ipcRenderer.send('raphael:hud:ignore-mouse', ignore),
    beginMove: () => ipcRenderer.send('raphael:hud:begin-move'),
    endMove: () => ipcRenderer.send('raphael:hud:end-move'),
    moveBy: delta => ipcRenderer.send('raphael:hud:move-by', delta),
    setWorkspaceTransfer: transferring => ipcRenderer.send('raphael:hud:workspace-transfer', transferring),
    setBounds: bounds => ipcRenderer.send('raphael:hud:set-bounds', bounds),
    resetLayout: () => ipcRenderer.invoke('raphael:hud:reset-layout'),
    // Whether the band covers the window below the bar. Main pairs it with the
    // user's translucency setting to decide the native frost (macOS vibrancy /
    // Windows 11 DWM backdrop) — see hudFrostFor.
    setFrost: showing => ipcRenderer.invoke('raphael:hud:frost', showing),
    // The HUD tells main which session it is on; main hands that back to the
    // app window when the HUD closes, so the app can re-home onto it.
    setSession: sessionId => ipcRenderer.send('raphael:hud:session', sessionId),
    onGoto: callback => {
      const listener = (_event, sessionId) => callback(sessionId)
      ipcRenderer.on('raphael:hud:goto', listener)

      return () => ipcRenderer.removeListener('raphael:hud:goto', listener)
    },
    onChanged: callback => {
      const listener = (_event, state) => callback(state)
      ipcRenderer.on('raphael:hud:changed', listener)

      return () => ipcRenderer.removeListener('raphael:hud:changed', listener)
    },
    // Linux only, and silent elsewhere: where the cursor is, in page
    // coordinates, or null when it has left the window. Stands in for the
    // mousemove that `setIgnoreMouseEvents(true, { forward: true })` delivers on
    // macOS and Windows but not here.
    onCursor: callback => {
      const listener = (_event, point) => callback(point)
      ipcRenderer.on('raphael:hud:cursor', listener)

      return () => ipcRenderer.removeListener('raphael:hud:cursor', listener)
    },
    // Main's game-overlay watch: whether a fullscreen app (a game) is under
    // the HUD, so the renderer can step back to the low-opacity overlay
    // treatment while one owns the screen.
    onGameOverlay: callback => {
      const listener = (_event, state) => callback(state)
      ipcRenderer.on('raphael:hud:game-overlay', listener)

      return () => ipcRenderer.removeListener('raphael:hud:game-overlay', listener)
    }
  },
  hudModifier: {
    getSettings: () => ipcRenderer.invoke('raphael:hud-modifier:settings:get'),
    setEnabled: enabled => ipcRenderer.invoke('raphael:hud-modifier:settings:set', enabled),
    openPermissionSettings: () => ipcRenderer.invoke('raphael:hud-modifier:permission'),
    onStatus: callback => {
      const listener = (_event: Electron.IpcRendererEvent, status: HudModifierStatus) => callback(status)
      ipcRenderer.on('raphael:hud-modifier:status', listener)

      return () => ipcRenderer.removeListener('raphael:hud-modifier:status', listener)
    }
  } satisfies HudModifierApi,
  // macOS native screenshot gesture; captures require a main-issued request.
  screenshot:
    process.platform === 'darwin'
      ? {
          getSettings: () => ipcRenderer.invoke('raphael:screenshot:settings:get'),
          setEnabled: enabled => ipcRenderer.invoke('raphael:screenshot:settings:set', enabled),
          openPermissionSettings: kind => ipcRenderer.invoke('raphael:screenshot:permission', kind),
          capture: requestId => ipcRenderer.invoke('raphael:screenshot:capture', requestId),
          onStatus: callback => {
            const listener = (_event, status) => callback(status)
            ipcRenderer.on('raphael:screenshot:status', listener)

            return () => ipcRenderer.removeListener('raphael:screenshot:status', listener)
          },
          onRequest: callback => {
            const channel = 'raphael:screenshot:request'
            const listener = (_event, requestId) => callback(requestId)

            if (ipcRenderer.listenerCount(channel) === 0) {
              ipcRenderer.send('raphael:screenshot:subscribe', true)
            }

            ipcRenderer.on(channel, listener)

            return () => {
              ipcRenderer.removeListener(channel, listener)

              if (ipcRenderer.listenerCount(channel) === 0) {
                ipcRenderer.send('raphael:screenshot:subscribe', false)
              }
            }
          }
        }
      : undefined,
  // Quick Entry: the global-hotkey mini composer window. Main owns the OS
  // shortcut + the persisted preference; the quick window only captures text
  // and hands it back, and the primary renderer submits it through the normal
  // prompt path.
  quickEntry: {
    getSettings: () => ipcRenderer.invoke('raphael:quick-entry:settings:get'),
    setSettings: patch => ipcRenderer.invoke('raphael:quick-entry:settings:set', patch),
    // Invoke returns the delivery result so the draft is not lost (#85590).
    submit: payload => ipcRenderer.invoke('raphael:quick-entry:submit', payload),
    // Main cannot invoke the primary renderer, so it receives this ack (#85590).
    ackSubmit: (correlationId, result) => ipcRenderer.send('raphael:quick-entry:ack', { correlationId, result }),
    dismiss: () => ipcRenderer.send('raphael:quick-entry:dismiss'),
    // Primary renderer → main → quick window: gateway connection state + the
    // recent-session options the target picker offers. Main caches the latest
    // payload so a freshly spawned quick window starts from truth.
    pushState: payload => ipcRenderer.send('raphael:quick-entry:state', payload),
    // Quick window subscribes to those pushes.
    onState: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:quick-entry:state', listener)

      return () => ipcRenderer.removeListener('raphael:quick-entry:state', listener)
    },
    // Main → primary renderer: a submit captured by the quick window.
    onSubmit: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:quick-entry:submit', listener)

      return () => ipcRenderer.removeListener('raphael:quick-entry:submit', listener)
    },
    // Main → quick window: you were just summoned (reset draft + refocus).
    onShown: callback => {
      const listener = () => callback()
      ipcRenderer.on('raphael:quick-entry:shown', listener)

      return () => ipcRenderer.removeListener('raphael:quick-entry:shown', listener)
    },
    // Main → quick window: the outcome of a submit whose relay already timed
    // out. Delivery is now KNOWN — reconcile the unknown state instead of
    // leaving the user to resend a prompt that may already be delivered.
    onLateResult: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:quick-entry:late-result', listener)

      return () => ipcRenderer.removeListener('raphael:quick-entry:late-result', listener)
    }
  },
  getBootProgress: () => ipcRenderer.invoke('raphael:boot-progress:get'),
  getConnectionConfig: profile => ipcRenderer.invoke('raphael:connection-config:get', profile),
  saveConnectionConfig: payload => ipcRenderer.invoke('raphael:connection-config:save', payload),
  applyConnectionConfig: payload => ipcRenderer.invoke('raphael:connection-config:apply', payload),
  testConnectionConfig: payload => ipcRenderer.invoke('raphael:connection-config:test', payload),
  // Plugin SDK host.setProfileBackend / clearProfileBackend: main confirms
  // natively before a plugin's backend serves, or stops serving, a profile.
  setProfileBackend: payload => ipcRenderer.invoke('raphael:profile-backend:set', payload),
  confirmSetProfileBackend: payload => ipcRenderer.invoke('raphael:profile-backend:confirm-set', payload),
  clearProfileBackend: payload => ipcRenderer.invoke('raphael:profile-backend:clear', payload),
  confirmClearProfileBackend: payload => ipcRenderer.invoke('raphael:profile-backend:confirm-clear', payload),
  // Opt-in OS-keychain encryption for stored gateway secrets (default off —
  // see secret-storage-policy.ts). get never touches the OS keychain.
  getSecretStorageEncryption: () => ipcRenderer.invoke('raphael:secret-storage:get'),
  setSecretStorageEncryption: (on: boolean) => ipcRenderer.invoke('raphael:secret-storage:set', on),
  // v2 multi-connection registry: named agent sources (local / remote / cloud / ssh).
  connections: {
    list: () => ipcRenderer.invoke('raphael:connections:list'),
    save: payload => ipcRenderer.invoke('raphael:connections:save', payload),
    remove: id => ipcRenderer.invoke('raphael:connections:remove', id),
    setPrimary: id => ipcRenderer.invoke('raphael:connections:set-primary', id),
    setLaunchMode: mode => ipcRenderer.invoke('raphael:connections:set-launch-mode', mode),
    setLastUsed: id => ipcRenderer.invoke('raphael:connections:set-last-used', id),
    test: id => ipcRenderer.invoke('raphael:connections:test', id),
    updateManaged: id => ipcRenderer.invoke('raphael:connections:update-managed', id),
    // Fan out `raphael update` to every eligible registered connection.
    // Optional excludeIds skips rows the caller updates through another path.
    updateAll: options => ipcRenderer.invoke('raphael:connections:update-all', options),
    // Registry lifecycle push (main → renderer): a connection was removed or
    // materially edited, so secondaries scoped to it must be disposed (and,
    // for edits, re-dialed at the new target).
    onChanged: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:connections:changed', listener)

      return () => ipcRenderer.removeListener('raphael:connections:changed', listener)
    }
  },
  sshConfigHosts: () => ipcRenderer.invoke('raphael:ssh-config:hosts'),
  sshResolveHost: host => ipcRenderer.invoke('raphael:ssh-config:resolve', host),
  probeConnectionConfig: remoteUrl => ipcRenderer.invoke('raphael:connection-config:probe', remoteUrl),
  // `options` lets a registry-editor draft sign in BEFORE it is saved: the
  // main process settles the draft's connection id up front so the login
  // window writes into the per-connection cookie jar the saved entry will
  // read (not the legacy shared jar an unsaved URL would fall back to).
  oauthLoginConnectionConfig: (remoteUrl, options) =>
    ipcRenderer.invoke('raphael:connection-config:oauth-login', remoteUrl, options),
  oauthLogoutConnectionConfig: remoteUrl => ipcRenderer.invoke('raphael:connection-config:oauth-logout', remoteUrl),
  // Raphael Cloud: one portal login powers discovery + silent per-agent sign-in
  // (cloud-auto-discovery Phase 3).
  cloud: {
    status: () => ipcRenderer.invoke('raphael:cloud:status'),
    login: () => ipcRenderer.invoke('raphael:cloud:login'),
    logout: () => ipcRenderer.invoke('raphael:cloud:logout'),
    discover: org => ipcRenderer.invoke('raphael:cloud:discover', org),
    agentSignIn: dashboardUrl => ipcRenderer.invoke('raphael:cloud:agent-sign-in', dashboardUrl)
  },
  profile: {
    getDefault: () => ipcRenderer.invoke('raphael:profile:default:get'),
    setDefault: (route: DesktopProfileRoute) => ipcRenderer.invoke('raphael:profile:default:set', route),
    onDefaultChanged: (callback: (route: DesktopProfileRoute | null) => void) => {
      const listener = (_event: Electron.IpcRendererEvent, route: DesktopProfileRoute | null) => callback(route)
      ipcRenderer.on('raphael:profile:default:changed', listener)

      return () => ipcRenderer.removeListener('raphael:profile:default:changed', listener)
    },
    get: () => ipcRenderer.invoke('raphael:profile:get'),
    remember: name => ipcRenderer.invoke('raphael:profile:remember', name),
    importConnections: (record: Record<string, string>) =>
      ipcRenderer.invoke('raphael:profile:connections:import', record),
    rememberConnection: (connectionId: string, profile: string) =>
      ipcRenderer.invoke('raphael:profile:connections:remember', connectionId, profile),
    set: name => ipcRenderer.invoke('raphael:profile:set', name)
  },
  // The handler resolves an expected 404 with a sentinel instead of rejecting
  // (Electron logs a stack for every rejected invoke). Turn it back into the
  // rejection the renderer expects — see electron/api-expected-404.ts.
  api: request => ipcRenderer.invoke('raphael:api', request).then(unwrapExpectedNotFound),
  notify: payload => ipcRenderer.invoke('raphael:notify', payload),
  notifySupported: () => ipcRenderer.invoke('raphael:notify:supported'),
  claimStartupLatency: () => ipcRenderer.invoke('raphael:startup-latency:claim'),
  requestMicrophoneAccess: () => ipcRenderer.invoke('raphael:requestMicrophoneAccess'),
  readWindowBelow: () => ipcRenderer.invoke('raphael:window:readBelow'),
  readFileDataUrl: filePath => ipcRenderer.invoke('raphael:readFileDataUrl', filePath),
  readFileDataUrlForAttach: filePath => ipcRenderer.invoke('raphael:readFileDataUrlForAttach', filePath),
  dataUrlReadMax: {
    get: () => ipcRenderer.invoke('raphael:data-url-read-max:get'),
    set: maxMb => ipcRenderer.invoke('raphael:data-url-read-max:set', maxMb)
  },
  readFileText: filePath => ipcRenderer.invoke('raphael:readFileText', filePath),
  readPluginSource: (filePath: string) => ipcRenderer.invoke('raphael:readPluginSource', filePath),
  selectPaths: options => ipcRenderer.invoke('raphael:selectPaths', options),
  selectSavePath: options => ipcRenderer.invoke('raphael:selectSavePath', options),
  saveTextFileAs: request => ipcRenderer.invoke('raphael:saveTextFileAs', request),
  writeClipboard: text => ipcRenderer.invoke('raphael:writeClipboard', text),
  readClipboard: () => ipcRenderer.invoke('raphael:readClipboard'),
  saveGatewayFile: payload => ipcRenderer.invoke('raphael:saveGatewayFile', payload),
  saveImageFromUrl: url => ipcRenderer.invoke('raphael:saveImageFromUrl', url),
  contextMenuEdit: command => ipcRenderer.invoke('raphael:context-menu:edit', command),
  contextMenuCopyImage: () => ipcRenderer.invoke('raphael:context-menu:copy-image'),
  contextMenuSpellcheck: action => ipcRenderer.invoke('raphael:context-menu:spellcheck', action),
  contextMenuGuestAddWord: payload => ipcRenderer.invoke('raphael:context-menu:guest-add-word', payload),
  spellcheckDictionary: (op, word) => ipcRenderer.invoke('raphael:spellcheck:dictionary', { op, word }),
  onContextMenuSpellcheck: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:context-menu-spellcheck', listener)

    return () => ipcRenderer.removeListener('raphael:context-menu-spellcheck', listener)
  },
  saveImageBuffer: (data, ext, name) => ipcRenderer.invoke('raphael:saveImageBuffer', { data, ext, name }),
  capturePreview: payload => ipcRenderer.invoke('raphael:capturePreview', payload),
  savePastedText: text => ipcRenderer.invoke('raphael:savePastedText', { text }),
  saveClipboardImage: () => ipcRenderer.invoke('raphael:saveClipboardImage'),
  getPathForFile: file => {
    try {
      return webUtils.getPathForFile(file) || ''
    } catch {
      return ''
    }
  },
  normalizePreviewTarget: (target, baseDir) => ipcRenderer.invoke('raphael:normalizePreviewTarget', target, baseDir),
  watchPreviewFile: url => ipcRenderer.invoke('raphael:watchPreviewFile', url),
  watchDirectory: dir => ipcRenderer.invoke('raphael:watchDirectory', dir),
  stopPreviewFileWatch: id => ipcRenderer.invoke('raphael:stopPreviewFileWatch', id),
  setActiveWork: payload => ipcRenderer.send('raphael:active-work', payload),
  scheduleStreamWorkWake: (token, delayMs) => ipcRenderer.send('raphael:stream-work-wake', { token, delayMs }),
  onStreamWorkWake: callback => {
    const listener = (_event, token) => callback(token)
    ipcRenderer.on('raphael:stream-work-ready', listener)

    return () => ipcRenderer.removeListener('raphael:stream-work-ready', listener)
  },
  setTitleBarTheme: payload => ipcRenderer.send('raphael:titlebar-theme', payload),
  setNativeTheme: mode => ipcRenderer.send('raphael:native-theme', mode),
  setTranslucency: payload => ipcRenderer.send('raphael:translucency', payload),
  setKeepAwake: mode => ipcRenderer.send('raphael:keep-awake', mode),
  // Once per computer, after a timed sleep interrupted a turn with keep-awake off.
  onKeepAwakeOffer: callback => {
    const listener = () => callback()
    ipcRenderer.on('raphael:keep-awake-offer', listener)

    return () => ipcRenderer.removeListener('raphael:keep-awake-offer', listener)
  },
  minimizeToTray: {
    get: () => ipcRenderer.invoke('raphael:minimize-to-tray:get'),
    set: on => ipcRenderer.invoke('raphael:minimize-to-tray:set', on),
    onChanged: callback => {
      const listener = (_event, status) => callback(status)
      ipcRenderer.on('raphael:minimize-to-tray:changed', listener)

      return () => ipcRenderer.removeListener('raphael:minimize-to-tray:changed', listener)
    }
  },
  setDisableF12: blocked => ipcRenderer.send('raphael:devtools:disable-f12', blocked),
  setF12ShortcutActive: active => ipcRenderer.send('raphael:f12ShortcutActive', Boolean(active)),
  onF12Shortcut: callback => {
    const listener = (_event, input) => callback(input)
    ipcRenderer.on('raphael:f12-shortcut', listener)

    return () => ipcRenderer.removeListener('raphael:f12-shortcut', listener)
  },
  setPreviewShortcutActive: active => ipcRenderer.send('raphael:previewShortcutActive', Boolean(active)),
  setPreviewGuestHidden: (webContentsId, hidden) =>
    ipcRenderer.send('raphael:preview-guest-hidden', { webContentsId, hidden: Boolean(hidden) }),
  beginPreviewGuestActivity: webContentsId => ipcRenderer.invoke('raphael:preview-guest-activity:begin', webContentsId),
  endPreviewGuestActivity: token => ipcRenderer.invoke('raphael:preview-guest-activity:end', token),
  executePreviewGuestScript: (token, code) => ipcRenderer.invoke('raphael:preview-guest-activity:script', token, code),
  syncPreviewSignins: request => ipcRenderer.invoke('raphael:preview-signins:sync', request),
  migratePreviewSigninsForProfile: (request: { oldProfile: string; newProfile: string }) =>
    ipcRenderer.invoke('raphael:preview-signins:profile-renamed', request),
  dropPreviewSigninsForProfile: (request: { profile: string }) =>
    ipcRenderer.invoke('raphael:preview-signins:profile-deleted', request),
  openExternal: url => ipcRenderer.invoke('raphael:openExternal', url),
  freeTierChallenge: {
    // Load the account service's challenge page in a hidden window (revealed
    // only if the page asks for the human). Resolves with how it ended.
    run: request => ipcRenderer.invoke('raphael:freeTierChallenge:run', request)
  },
  mcpOauth: {
    // One-shot loopback listener for MCP OAuth against remote backends: bind
    // on this machine, hand redirectUri to mcp.servers.oauth.start, then wait
    // for the provider redirect and relay code/state via oauth.callback.
    listen: () => ipcRenderer.invoke('raphael:mcp-oauth:listen'),
    wait: (id, timeoutMs) => ipcRenderer.invoke('raphael:mcp-oauth:wait', id, timeoutMs),
    cancel: id => ipcRenderer.invoke('raphael:mcp-oauth:cancel', id)
  },
  openPreviewInBrowser: url => ipcRenderer.invoke('raphael:openPreviewInBrowser', url),
  reachPreviewUrl: url => ipcRenderer.invoke('raphael:preview:reach', url),
  setActiveConnectionRoute: route => ipcRenderer.send('raphael:connection:active-route', route),
  fetchLinkTitle: url => ipcRenderer.invoke('raphael:fetchLinkTitle', url),
  resolveFavicon: url => ipcRenderer.invoke('raphael:resolveFavicon', url),
  sanitizeWorkspaceCwd: cwd => ipcRenderer.invoke('raphael:workspace:sanitize', cwd),
  settings: {
    getDefaultProjectDir: () => ipcRenderer.invoke('raphael:setting:defaultProjectDir:get'),
    setDefaultProjectDir: dir => ipcRenderer.invoke('raphael:setting:defaultProjectDir:set', dir),
    pickDefaultProjectDir: () => ipcRenderer.invoke('raphael:setting:defaultProjectDir:pick')
  },
  preparedSubmissions: {
    read: () => ipcRenderer.invoke('raphael:prepared-submissions:read'),
    update: (key, entry) => ipcRenderer.invoke('raphael:prepared-submissions:update', key, entry),
    compareAndSet: (key, expected, entry) =>
      ipcRenderer.invoke('raphael:prepared-submissions:compare-and-set', key, expected, entry)
  },
  zoom: {
    // Current zoom of this window, as { level, percent }.
    get: () => ipcRenderer.invoke('raphael:zoom:get'),
    // Synchronous zoom factor (1 = 100%). Coordinate math needs it in the
    // same tick as the event it converts, so no IPC round-trip here.
    factor: () => webFrame.getZoomFactor(),
    setPercent: percent => ipcRenderer.send('raphael:zoom:set-percent', percent),
    // Fires on every zoom change, including the Ctrl/Cmd +/-/0 shortcuts,
    // so the settings UI can stay in sync with the keyboard.
    onChanged: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:zoom:changed', listener)

      return () => ipcRenderer.removeListener('raphael:zoom:changed', listener)
    }
  },
  revealLogs: () => ipcRenderer.invoke('raphael:logs:reveal'),
  getRecentLogs: () => ipcRenderer.invoke('raphael:logs:recent'),
  // Fire-and-forget: persists a renderer error-boundary catch (with component
  // stack) to desktop.log so crashes survive the window (#79428).
  reportRendererError: report => ipcRenderer.send('raphael:logs:renderer-error', report),
  logLine: (line: string): void => ipcRenderer.send('raphael:logs:renderer-line', line),
  readDir: dirPath => ipcRenderer.invoke('raphael:fs:readDir', dirPath),
  gitRoot: startPath => ipcRenderer.invoke('raphael:fs:gitRoot', startPath),
  revealPath: targetPath => ipcRenderer.invoke('raphael:fs:reveal', targetPath),
  openDir: dirPath => ipcRenderer.invoke('raphael:fs:openDir', dirPath),
  desktopPluginsRoot: () => ipcRenderer.invoke('raphael:fs:desktopPluginsRoot'),
  reconcileDesktopPlugins: async () => (await ipcRenderer.invoke('raphael:fs:reconcileDesktopPlugins')).published,
  reconcileDesktopPluginsReport: () => ipcRenderer.invoke('raphael:fs:reconcileDesktopPlugins'),
  logsRoot: (profile?: string) => ipcRenderer.invoke('raphael:fs:logsRoot', profile),
  renamePath: (targetPath, newName) => ipcRenderer.invoke('raphael:fs:rename', targetPath, newName),
  writeTextFile: (filePath, content) => ipcRenderer.invoke('raphael:fs:writeText', filePath, content),
  trashPath: targetPath => ipcRenderer.invoke('raphael:fs:trash', targetPath),
  pluginFiles: {
    request: (pluginId, labels) => ipcRenderer.invoke('raphael:pluginFiles:request', pluginId, labels),
    grants: pluginId => ipcRenderer.invoke('raphael:pluginFiles:grants', pluginId),
    revoke: (pluginId, folderId) => ipcRenderer.invoke('raphael:pluginFiles:revoke', pluginId, folderId),
    op: (pluginId, request) => ipcRenderer.invoke('raphael:pluginFiles:op', pluginId, request),
    onChanged: callback => {
      const listener = (_event, change) => callback(change)
      ipcRenderer.on('raphael:pluginFiles:changed', listener)

      return () => ipcRenderer.removeListener('raphael:pluginFiles:changed', listener)
    }
  },
  git: {
    worktreeList: repoPath => ipcRenderer.invoke('raphael:git:worktreeList', repoPath),
    worktreeAdd: (repoPath, options) => ipcRenderer.invoke('raphael:git:worktreeAdd', repoPath, options),
    worktreeRemove: (repoPath, worktreePath, options) =>
      ipcRenderer.invoke('raphael:git:worktreeRemove', repoPath, worktreePath, options),
    branchSwitch: (repoPath, branch) => ipcRenderer.invoke('raphael:git:branchSwitch', repoPath, branch),
    branchList: repoPath => ipcRenderer.invoke('raphael:git:branchList', repoPath),
    baseBranchList: repoPath => ipcRenderer.invoke('raphael:git:baseBranchList', repoPath),
    repoStatus: repoPath => ipcRenderer.invoke('raphael:git:repoStatus', repoPath),
    fileDiff: (repoPath, filePath) => ipcRenderer.invoke('raphael:git:fileDiff', repoPath, filePath),
    scanRepos: (roots, options) => ipcRenderer.invoke('raphael:git:scanRepos', roots, options),
    review: {
      list: (repoPath, scope, baseRef) => ipcRenderer.invoke('raphael:git:review:list', repoPath, scope, baseRef),
      diff: (repoPath, filePath, scope, baseRef, staged) =>
        ipcRenderer.invoke('raphael:git:review:diff', repoPath, filePath, scope, baseRef, staged),
      stage: (repoPath, filePath) => ipcRenderer.invoke('raphael:git:review:stage', repoPath, filePath),
      unstage: (repoPath, filePath) => ipcRenderer.invoke('raphael:git:review:unstage', repoPath, filePath),
      revert: (repoPath, filePath) => ipcRenderer.invoke('raphael:git:review:revert', repoPath, filePath),
      revParse: (repoPath, ref) => ipcRenderer.invoke('raphael:git:review:revParse', repoPath, ref),
      commit: (repoPath, message, push) => ipcRenderer.invoke('raphael:git:review:commit', repoPath, message, push),
      commitContext: repoPath => ipcRenderer.invoke('raphael:git:review:commitContext', repoPath),
      push: repoPath => ipcRenderer.invoke('raphael:git:review:push', repoPath),
      shipInfo: repoPath => ipcRenderer.invoke('raphael:git:review:shipInfo', repoPath),
      prList: (repoPath, branches, numbers) =>
        ipcRenderer.invoke('raphael:git:review:prList', repoPath, branches, numbers),
      createPr: repoPath => ipcRenderer.invoke('raphael:git:review:createPr', repoPath)
    }
  },
  terminal: {
    attach: id => ipcRenderer.invoke('raphael:terminal:attach', id),
    cwd: id => ipcRenderer.invoke('raphael:terminal:cwd', id),
    dispose: id => ipcRenderer.invoke('raphael:terminal:dispose', id),
    resize: (id, size) => ipcRenderer.invoke('raphael:terminal:resize', id, size),
    start: options => ipcRenderer.invoke('raphael:terminal:start', options),
    write: (id, data) => ipcRenderer.invoke('raphael:terminal:write', id, data),
    onData: (id, callback) => {
      const channel = `raphael:terminal:${id}:data`
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on(channel, listener)

      return () => ipcRenderer.removeListener(channel, listener)
    },
    onExit: (id, callback) => {
      const channel = `raphael:terminal:${id}:exit`
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on(channel, listener)

      return () => ipcRenderer.removeListener(channel, listener)
    }
  },
  onClosePreviewRequested: callback => {
    const listener = () => callback()
    ipcRenderer.on('raphael:close-preview-requested', listener)

    return () => ipcRenderer.removeListener('raphael:close-preview-requested', listener)
  },
  onPreviewNav: callback => {
    const listener = (_event, command) => callback(command)
    ipcRenderer.on('raphael:preview-nav', listener)

    return () => ipcRenderer.removeListener('raphael:preview-nav', listener)
  },
  onOpenFolderRequested: callback => {
    const listener = () => callback()
    ipcRenderer.on('raphael:open-folder-requested', listener)

    return () => ipcRenderer.removeListener('raphael:open-folder-requested', listener)
  },
  onOpenUpdatesRequested: callback => {
    const listener = () => callback()
    ipcRenderer.on('raphael:open-updates', listener)

    return () => ipcRenderer.removeListener('raphael:open-updates', listener)
  },
  onDeepLink: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:deep-link', listener)

    return () => ipcRenderer.removeListener('raphael:deep-link', listener)
  },
  signalDeepLinkReady: () => ipcRenderer.invoke('raphael:deep-link-ready'),
  probePluginRepo: payload => ipcRenderer.invoke('raphael:plugin:probe', payload),
  installDesktopPlugin: payload => ipcRenderer.invoke('raphael:plugin:installDesktop', payload),
  removeDesktopPlugin: payload => ipcRenderer.invoke('raphael:plugin:removeDesktop', payload),
  onWindowStateChanged: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:window-state-changed', listener)

    return () => ipcRenderer.removeListener('raphael:window-state-changed', listener)
  },
  onFocusSession: callback => {
    const listener = (_event, sessionId) => callback(sessionId)
    ipcRenderer.on('raphael:focus-session', listener)

    return () => ipcRenderer.removeListener('raphael:focus-session', listener)
  },
  onNotificationAction: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:notification-action', listener)

    return () => ipcRenderer.removeListener('raphael:notification-action', listener)
  },
  onNotificationActivate: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:notification-activate', listener)

    return () => ipcRenderer.removeListener('raphael:notification-activate', listener)
  },
  onExternalOpenFailed: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:external-open-failed', listener)

    return () => ipcRenderer.removeListener('raphael:external-open-failed', listener)
  },
  onPreviewFileChanged: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:preview-file-changed', listener)

    return () => ipcRenderer.removeListener('raphael:preview-file-changed', listener)
  },
  onBackendExit: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:backend-exit', listener)

    return () => ipcRenderer.removeListener('raphael:backend-exit', listener)
  },
  // Soft gateway-mode apply finished tearing down the primary backend. Renderer
  // should wipe session lists + re-dial without a window reload. `detail.profile`
  // names the one profile whose route moved (a plugin's setProfileBackend).
  onConnectionApplied: callback => {
    const listener = (_event, detail) => callback(detail && typeof detail === 'object' ? detail : {})
    ipcRenderer.on('raphael:connection:applied', listener)

    return () => ipcRenderer.removeListener('raphael:connection:applied', listener)
  },
  onPowerResume: callback => {
    const listener = () => callback()
    ipcRenderer.on('raphael:power-resume', listener)

    return () => ipcRenderer.removeListener('raphael:power-resume', listener)
  },
  // AC ↔ battery transitions; renderers slow their backstop polls on battery.
  getOnBattery: () => ipcRenderer.invoke('raphael:power-battery:get'),
  onBatteryChanged: callback => {
    const listener = (_event, onBattery) => callback(Boolean(onBattery))
    ipcRenderer.on('raphael:power-battery', listener)

    return () => ipcRenderer.removeListener('raphael:power-battery', listener)
  },
  // Whether the user is at this computer, by the OS idle clock where one is trustworthy.
  presence: {
    get: () => ipcRenderer.invoke('raphael:presence:get'),
    onChange: callback => {
      const listener = (_event, snapshot) => callback(snapshot)
      ipcRenderer.on('raphael:presence', listener)

      return () => ipcRenderer.removeListener('raphael:presence', listener)
    }
  },
  onBootProgress: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:boot-progress', listener)

    return () => ipcRenderer.removeListener('raphael:boot-progress', listener)
  },
  // First-launch bootstrap progress -- emitted by the install.ps1 stage
  // runner in main.ts (apps/desktop/electron/bootstrap-runner.ts).
  // Renderer's install overlay subscribes to live events and queries the
  // current snapshot via getBootstrapState() to recover after a devtools
  // reload mid-bootstrap.
  getBootstrapState: () => ipcRenderer.invoke('raphael:bootstrap:get'),
  probeLocalBackend: () => ipcRenderer.invoke('raphael:local-backend:probe'),
  continueBootstrapLocal: () => ipcRenderer.invoke('raphael:bootstrap:continue-local'),
  recycleBackend: profile => ipcRenderer.invoke('raphael:backend:recycle', profile),
  resetBootstrap: () => ipcRenderer.invoke('raphael:bootstrap:reset'),
  updateHold: {
    recheck: () => ipcRenderer.invoke('raphael:update-hold:recheck'),
    quit: () => ipcRenderer.invoke('raphael:update-hold:quit'),
    startAnyway: (request: { holdId: string; confirmed: true }) =>
      ipcRenderer.invoke('raphael:update-hold:start-anyway', request)
  },
  repairBootstrap: () => ipcRenderer.invoke('raphael:bootstrap:repair'),
  cancelBootstrap: () => ipcRenderer.invoke('raphael:bootstrap:cancel'),
  onBootstrapEvent: callback => {
    const listener = (_event, payload) => callback(payload)
    ipcRenderer.on('raphael:bootstrap:event', listener)

    return () => ipcRenderer.removeListener('raphael:bootstrap:event', listener)
  },
  getVersion: (scope?: { connectionId?: string; profile?: string }) => ipcRenderer.invoke('raphael:version', scope),
  relaunchApp: () => ipcRenderer.invoke('raphael:app:relaunch'),
  getMachineProfile: () => ipcRenderer.invoke('raphael:machine:profile'),
  getRemoteDisplayReason: () => ipcRenderer.invoke('raphael:get-remote-display-reason'),
  uninstall: {
    summary: () => ipcRenderer.invoke('raphael:uninstall:summary'),
    run: mode => ipcRenderer.invoke('raphael:uninstall:run', { mode }),
    openAppsSettings: () => ipcRenderer.invoke('raphael:uninstall:openAppsSettings')
  },
  updates: {
    check: opts => ipcRenderer.invoke('raphael:updates:check', opts),
    apply: opts => ipcRenderer.invoke('raphael:updates:apply', opts),
    setChannel: name => ipcRenderer.invoke('raphael:updates:channel:set', name),
    onProgress: callback => {
      const listener = (_event, payload) => callback(payload)
      ipcRenderer.on('raphael:updates:progress', listener)

      return () => ipcRenderer.removeListener('raphael:updates:progress', listener)
    },
    takePendingRun: () => ipcRenderer.invoke('raphael:updates:metric:take'),
    ackPendingRun: sent => ipcRenderer.invoke('raphael:updates:metric:ack', sent),
    onPendingRun: callback => {
      const listener = () => callback()
      ipcRenderer.on('raphael:updates:metric:pending', listener)

      return () => ipcRenderer.removeListener('raphael:updates:metric:pending', listener)
    }
  },
  desktopMetrics: {
    setEnabled: (on, profile) => ipcRenderer.invoke('raphael:desktop-metrics:set-enabled', on, profile),
    takeRendererCrashes: () => ipcRenderer.invoke('raphael:desktop-metrics:crash:take'),
    ackRendererCrashes: sent => ipcRenderer.invoke('raphael:desktop-metrics:crash:ack', sent)
  },
  themes: {
    fetchMarketplace: id => ipcRenderer.invoke('raphael:vscode-theme:fetch', id),
    searchMarketplace: query => ipcRenderer.invoke('raphael:vscode-theme:search', query)
  },
  // Find-in-page (Ctrl/Cmd+F): delegates to Electron's
  // webContents.findInPage on the IPC sender's window so a Cmd+F pressed
  // in a secondary session window searches THAT window, not the primary.
  // `onFoundInPage` returns the unsubscribe fn; the renderer wires it via
  // `initFindInPageListener` in store/find-in-page.ts and tears it down
  // when the FindBar unmounts.
  findInPage: (query, options) => ipcRenderer.invoke('raphael:find-in-page', query, options),
  stopFindInPage: () => ipcRenderer.invoke('raphael:stop-find-in-page'),
  onFoundInPage: callback => {
    const listener = (_event, result) => callback(result)
    ipcRenderer.on('raphael:found-in-page', listener)

    return () => ipcRenderer.removeListener('raphael:found-in-page', listener)
  },
  // Main-process `before-input-event` forwards Ctrl/Cmd+F here so renderer
  // can open the FindBar even when the GTK compositor has already grabbed
  // the chord at the windowing layer (#81727).
  onOpenFindBarRequested: callback => {
    const listener = () => callback()
    ipcRenderer.on('raphael:open-find-bar', listener)

    return () => ipcRenderer.removeListener('raphael:open-find-bar', listener)
  }
})
