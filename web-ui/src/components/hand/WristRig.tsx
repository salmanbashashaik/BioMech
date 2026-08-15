import type { ReactNode } from "react";

import { JointMarker } from "./JointMarker";
import { deg2rad } from "./materials";

interface WristRigProps {
  flexionDeg: number;
  gimbalDeg: number;
  pronationDeg: number;
  deviationDeg: number;
  showJointAxes?: boolean;
  children: ReactNode;
}

// Static structural tilt (degrees) between the primary flexion axis and the
// secondary gimbal axis -- see the module doc comment below.
const GIMBAL_TILT_DEG = 45;

/** 4-DoF wrist parent transform: pronation/supination (twist about the
 * forearm's long axis) -> flexion/extension -> a second gimbal-tilt DoF ->
 * radial/ulnar deviation, wrapping the palm + thumb + fingers passed as
 * children.
 *
 * The gimbal DoF is implemented as a real second rotational axis, not a
 * redundant repeat of flexion: it's sandwiched between a +45deg and -45deg
 * static tilt (`rotation={[0,0,deg2rad(±45)]}` groups below), which is a
 * conjugation -- when gimbalDeg is 0 the +/-45 tilts exactly cancel
 * (identity), and when nonzero it rotates about the axis flexion's frame
 * gets mapped to by that +45 tilt (diagonal between the flexion and
 * deviation axes), not about flexion's own axis. That's a genuine
 * two-ring gimbal/universal-joint arrangement, giving articulation beyond
 * a human wrist's 3 anatomical DoF (see postures.py's module docstring). */
export function WristRig({
  flexionDeg,
  gimbalDeg,
  pronationDeg,
  deviationDeg,
  showJointAxes = false,
  children,
}: WristRigProps) {
  return (
    <group rotation={[0, 0, deg2rad(pronationDeg)]}>
      <group rotation={[deg2rad(flexionDeg), 0, 0]}>
        <JointMarker radius={0.16} length={0.5} showAxes={showJointAxes} />
        <group rotation={[0, 0, deg2rad(GIMBAL_TILT_DEG)]}>
          <group rotation={[deg2rad(gimbalDeg), 0, 0]}>
            <group rotation={[0, 0, deg2rad(-GIMBAL_TILT_DEG)]}>
              <JointMarker radius={0.11} length={0.32} showAxes={showJointAxes} />
              <group rotation={[0, deg2rad(deviationDeg), 0]}>{children}</group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
}
