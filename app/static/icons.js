/* Residuals hand-drawn line icon set — shared by the practice app and the live room.
   Drawn, not generated: asymmetric arcs, circles that don't quite close as
   perfect circles, endpoints that wobble off the ideal vertex. Single stroke,
   single weight, no emoji, no icon-font dependency. */
const ICON_PATHS = {
  mic: '<path d="M12.2 3.4c-1.6-.1-3 1.3-3 3v5.4c-.1 1.7 1.2 3 2.9 3.1 1.7.1 3-1.3 3-3V6.4c.1-1.7-1.3-3-2.9-3Z"/><path d="M6.3 11.2v1.1c-.1 3.2 2.6 5.9 5.8 5.8 3.2 0 5.9-2.6 5.8-5.8v-1.2"/><path d="M12.1 18.2v2.9"/><path d="M9 21.2c1.9-.4 3.9-.4 5.8.1"/>',
  cap: '<path d="M12.1 5.3 2.4 9.7l9.7 4.3 9.6-4.4-9.6-4.3Z"/><path d="M6.4 12v4.6c-.1 1.3 2.6 2.5 5.7 2.6 3.1.1 5.9-1.2 5.9-2.5l-.1-4.6"/><path d="M20.7 9.8l.3 5.1"/>',
  clipboard: '<path d="M7.3 4.2h9.4a2 2 0 0 1 2 2v12.9a2 2 0 0 1-2 2H7.3a2 2 0 0 1-2-2V6.2a2 2 0 0 1 2-2Z"/><path d="M9.2 4.3V3.5c0-.6.4-1.1 1-1.1h3.6c.6 0 1.1.5 1.1 1.1v.8"/><path d="M9.2 11.2c1.9-.3 3.8-.3 5.7 0"/><path d="M9.3 15.1c1.8-.3 3.7-.2 5.5.1"/><path d="M9.2 7.3c1.9-.3 3.9-.3 5.8 0"/>',
  shuffle: '<path d="M3.1 6.2h3.4c2 0 3.1 1 4.3 2.7"/><path d="M3.1 17.9h3.4c2 0 3.1-1 4.3-2.7"/><path d="M13.9 6.2h3.3c1.5 0 2.3.6 3 1.5"/><path d="M13.9 17.9h3.3c1.5 0 2.3-.6 3-1.5"/><path d="M18.1 4.1l2.5 2.6-2.4 2.3"/><path d="M18.1 15.1l2.5 2.6-2.4 2.3"/>',
  target: '<path d="M19.9 12.4c.1 4.3-3.5 7.9-7.9 7.8-4.4-.1-8-3.7-7.9-8C4.2 7.8 7.8 4.1 12.2 4.2c4.4.1 7.6 3.7 7.7 8.2Z"/><path d="M16.4 12.3c.1 2.4-1.9 4.5-4.3 4.4-2.4-.1-4.4-2-4.3-4.4.1-2.4 2-4.5 4.4-4.4 2.4.1 4.2 2 4.2 4.4Z"/><path d="M13.1 12.1a1.1 1.1 0 1 1-2.2 0 1.1 1.1 0 0 1 2.2 0Z"/>',
  volume: '<path d="M4.1 9.2v5.7h3.9l5 4V5.2l-5 4H4.1Z"/><path d="M16.4 9.3a4 4 0 0 1 .1 5.5"/><path d="M18.9 7.2a7.3 7.3 0 0 1 .1 9.7"/>',
  download: '<path d="M12.1 3.3c.1 3.9 0 7.8-.1 11.7"/><path d="M7.3 10.4c1.5 1.6 3 3.1 4.6 4.6 1.6-1.6 3.2-3.2 4.7-4.8"/><path d="M5.2 19.3c4.5-.4 9-.4 13.5.1"/>',
  refresh: '<path d="M4.2 12.1a7.9 7.9 0 0 1 13.6-5.6l2.2 1.9"/><path d="M20 4.3v4.1h-4.1"/><path d="M19.8 11.9a7.9 7.9 0 0 1-13.6 5.6L4 15.6"/><path d="M4 19.7v-4.1h4.1"/>',
  check: '<path d="M5.3 12.8c1.4 1.5 2.8 3 4.2 4.5 3.1-3.5 6.2-6.9 9.3-10.2"/>',
  cross: '<path d="M6.4 6.3c3.7 3.7 7.4 7.5 11.1 11.3"/><path d="M17.6 6.2C13.9 10 10.2 13.8 6.4 17.7"/>',
  users: '<path d="M12.1 8a3.1 3.1 0 1 1-6.2.1A3.1 3.1 0 0 1 12.1 8Z"/><path d="M3.6 19.1c-.1-3.3 2.5-5.6 5.4-5.6 2.9-.1 5.6 2.2 5.6 5.5"/><path d="M15.1 5.4a3.2 3.2 0 0 1 .1 6.1"/><path d="M17.4 13.7c2.1.6 3.1 2.3 3.2 5.3"/>',
  spark: '<path d="M12.1 3.6c.5 2.1.9 3.9 1.8 5.2 1.3 1 3.1 1.4 5.3 1.7-2.2.4-4 .8-5.3 1.8-.9 1.3-1.3 3.1-1.8 5.2-.5-2.1-1-3.9-1.9-5.2-1.3-1-3-1.3-5.2-1.6 2.2-.4 3.9-.7 5.2-1.7 1-1.3 1.4-3.2 1.9-5.4Z"/><path d="M19 4.5l.7 1.6"/><path d="M4.6 17.3l1.5.8"/>',
};
function iconSvg(name){
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${ICON_PATHS[name]||''}</svg>`;
}
function hydrateIcons(root){
  (root||document).querySelectorAll('[data-icon]').forEach(el=>{ el.innerHTML=iconSvg(el.dataset.icon); });
}
