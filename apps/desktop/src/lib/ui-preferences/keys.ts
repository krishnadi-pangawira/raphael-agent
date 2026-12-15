/**
 * Which persisted keys are machine-level UI preferences (#145213).
 *
 * Only these leave localStorage for the machine's shared store, so native
 * Desktop and every browser that opens this machine's Webapp show the same
 * choices. Scoped families keep their scope inside the key name (a
 * `….profile.<name>` or per-connection suffix): only the location changes.
 *
 * Deliberately NOT here (they stay in this browser/window):
 * - credentials, grants and connection config: gateway registry, custom model
 *   endpoints, plugin decisions and preview-script grants, embed permissions;
 * - per-window or per-device runtime state: layout tree, open tiles and tabs,
 *   last route/session, scroll, zoom, pet and popout geometry, keep-awake;
 * - drafts, queues, journals and caches: composer queue, in-flight turns,
 *   pending/prepared submissions, previews, pricing, backend skin cache, the
 *   "provider configured" onboarding cache (each backend answers that itself);
 * - one-off notices: butterbar, update and real-profile prompts.
 */

const SHARED_KEYS: ReadonlySet<string> = new Set([
  // Appearance.
  'raphael-desktop-theme-v2',
  'raphael-desktop-mode-v1',
  'raphael-desktop-profile-themes-v1',
  'raphael-desktop-profile-modes-v1',
  'raphael-desktop-user-themes-v1',
  'raphael.desktop.backdrop.v1',
  'raphael.desktop.chat-text-scale.v1',
  'raphael.desktop.interfaceMode.v1',
  'raphael.desktop.textDirection',
  'raphael.desktop.translucency.v2',
  'raphael.desktop.user-bubble-transparency.v1',
  // Sessions sidebar and profile rail.
  'raphael.desktop.agentsGroupedByWorkspace',
  'raphael.desktop.profileColors',
  'raphael.desktop.profileOrder',
  'raphael.desktop.profileRailVisible',
  'raphael.desktop.sessionListDensity',
  'raphael.desktop.sessionOrder',
  'raphael.desktop.sessionOrder.manual',
  'raphael.desktop.showAllProfiles',
  'raphael.desktop.sidebarAgentsGrouped.allProfiles',
  'raphael.desktop.sidebarCardRows',
  'raphael.desktop.sidebarGrouping',
  'raphael.desktop.sidebarGrouping.allProfiles',
  'raphael.desktop.sidebarRowMeta',
  'raphael.desktop.sidebarShowAllSessions',
  'raphael.desktop.sidebarShowArchived',
  'raphael.desktop.sidebarSortKey',
  // Status bar.
  'raphael.desktop.statusbarHidden.v2',
  'raphael.desktop.statusbarVisible.v2',
  // Transcript and tools.
  'raphael.desktop.hideThreadTimeline',
  'raphael.desktop.reasoning.collapsedByDefault',
  'raphael.desktop.toolView.hideCodeDiffs',
  'raphael.desktop.toolView.technical',
  // Shell, panes and behaviour.
  'raphael.desktop.alwaysExternalLinks.v1',
  'raphael.desktop.capabilities.catalogCardView',
  'raphael.desktop.composerPopout.enabled',
  'raphael.desktop.composerPopout.gesturesEnabled',
  'raphael.desktop.files.showIgnored',
  'raphael.desktop.keybinds',
  'raphael.desktop.layoutPresets.v2',
  'raphael.desktop.panesFlipped',
  'raphael.desktop.tabStripDefault',
  'raphael.desktop.titlebarAppActions',
  // Guidance: what the user already skipped, saw or dismissed does not come
  // back in every new browser or origin (#145600).
  'raphael-onboarding-skipped-v1',
  'raphael.desktop.tips.last.v1',
  'raphael.desktop.tips.next.v1',
  'raphael.desktop.tips.retired.v1',
  'raphael.desktop.tips.rotation.v1',
  'raphael.desktop.tips.shownAt.v1',
  'raphael.desktop.tours.v1',
  // Sound and media.
  'raphael.desktop.autoSpeakReplies',
  'raphael.desktop.completionSoundVariantId',
  'raphael.desktop.hapticsMuted',
  'raphael.desktop.videoPlaybackSpeed',
  // Model picker.
  'raphael.desktop.collapsed-providers',
  'raphael.desktop.favorite-models',
  // visible-models is a diff against known-models: they only make sense together.
  'raphael.desktop.known-models',
  'raphael.desktop.model-presets',
  'raphael.desktop.visible-models'
])

/** Families whose scope rides in the key suffix (gateway aliases/order/collapsed). */
const SHARED_PREFIXES: readonly string[] = ['raphael.desktop.sidebar.gatewayGroups.v1.']

export function isSharedPreferenceKey(key: string): boolean {
  return SHARED_KEYS.has(key) || SHARED_PREFIXES.some(prefix => key.startsWith(prefix))
}
