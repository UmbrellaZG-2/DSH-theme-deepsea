// DeepSea ships as a pure client skin: stylesheet, artwork, theme tokens and the
// badge all live in client.js (see package.json dsh.client). This host half only
// exists so the bundle patch row resolves to a module; it injects nothing.
export function apply() {}
