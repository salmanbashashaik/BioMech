import { TITANIUM_MATERIAL } from "./materials";

interface JointMarkerProps {
  radius?: number;
  length?: number;
  showAxes?: boolean;
  axesSize?: number;
}

/** Small knuckle cylinder aligned with the local flexion axis (X), plus an
 * optional XYZ axes gizmo for the joint-frame overlay toggle. */
export function JointMarker({ radius = 0.09, length = 0.12, showAxes = false, axesSize = 0.22 }: JointMarkerProps) {
  return (
    <group>
      <mesh rotation={[0, 0, Math.PI / 2]} castShadow>
        <cylinderGeometry args={[radius, radius, length, 12]} />
        <meshStandardMaterial {...TITANIUM_MATERIAL} />
      </mesh>
      {showAxes && <axesHelper args={[axesSize]} />}
    </group>
  );
}
