// Shared PBR material constants for the robotic hand rig -- matte carbon
// fiber phalanges, brushed titanium joints, soft silicone fingertip pads.
// Reused across FingerRig/ThumbRig/WristRig/Hand3D so the whole rig reads
// as one consistent material system.

export const CARBON_MATERIAL = {
  color: "#2c3a52",
  roughness: 0.55,
  metalness: 0.25,
} as const;

export const TITANIUM_MATERIAL = {
  color: "#9aa4ad",
  roughness: 0.35,
  metalness: 0.85,
} as const;

export const SILICONE_PAD_MATERIAL = {
  color: "#15181c",
  roughness: 0.92,
  metalness: 0.0,
} as const;

export const TENDON_MATERIAL = {
  color: "#5b6772",
  roughness: 0.4,
  metalness: 0.7,
} as const;

export const PALM_MATERIAL = {
  color: "#242f40",
  roughness: 0.55,
  metalness: 0.25,
} as const;

export const AXIS_COLORS = { x: "#e0764a", y: "#5ec98f", z: "#4ca6c9" } as const;

export const deg2rad = (d: number) => (d * Math.PI) / 180;
