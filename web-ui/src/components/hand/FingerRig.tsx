import { Line, RoundedBox } from "@react-three/drei";

import { JointMarker } from "./JointMarker";
import { CARBON_MATERIAL, SILICONE_PAD_MATERIAL, TENDON_MATERIAL, deg2rad } from "./materials";

const SKELETON_COLOR = "#f2f6fb";

export interface FingerRigProps {
  basePosition: [number, number, number];
  baseSpreadDeg: number; // static relaxed-splay offset, live abduction adds on top
  proximalLength: number;
  intermediateLength: number;
  distalLength: number;
  thickness: number;
  mcpFlexionDeg: number;
  mcpAbductionDeg: number;
  pipFlexionDeg: number;
  dipFlexionDeg: number;
  showJointAxes?: boolean;
}

/** One 4-DoF finger: MCP (flexion + abduction), PIP, DIP -- three phalanx
 * segments driven by real forward-kinematics transform hierarchy (each
 * nested <group> IS the FK: R3F's scene graph composes these rotations/
 * translations exactly the way a kinematic chain would). */
export function FingerRig({
  basePosition,
  baseSpreadDeg,
  proximalLength,
  intermediateLength,
  distalLength,
  thickness,
  mcpFlexionDeg,
  mcpAbductionDeg,
  pipFlexionDeg,
  dipFlexionDeg,
  showJointAxes = false,
}: FingerRigProps) {
  return (
    <group position={basePosition} rotation={[0, 0, deg2rad(baseSpreadDeg)]}>
      {/* MCP abduction (side-to-side, around the palm-normal Y axis) */}
      <group rotation={[0, deg2rad(mcpAbductionDeg), 0]}>
        <JointMarker showAxes={showJointAxes} />
        {/* MCP flexion */}
        <group rotation={[deg2rad(mcpFlexionDeg), 0, 0]}>
          <RoundedBox
            args={[thickness, thickness, proximalLength]}
            radius={thickness * 0.35}
            smoothness={3}
            position={[0, 0, proximalLength / 2]}
            castShadow
          >
            <meshStandardMaterial {...CARBON_MATERIAL} />
          </RoundedBox>
          {showJointAxes && (
            <Line points={[[0, 0, 0], [0, 0, proximalLength]]} color={SKELETON_COLOR} lineWidth={1.5} />
          )}
          {/* Dorsal tendon linkage (decorative) */}
          <mesh
            position={[0, thickness * 0.4, proximalLength / 2]}
            rotation={[Math.PI / 2, 0, 0]}
          >
            <cylinderGeometry args={[0.02, 0.02, proximalLength * 0.9, 6]} />
            <meshStandardMaterial {...TENDON_MATERIAL} />
          </mesh>

          <group position={[0, 0, proximalLength]}>
            <JointMarker
              radius={thickness * 0.45}
              length={thickness * 1.3}
              showAxes={showJointAxes}
            />
            {/* PIP flexion */}
            <group rotation={[deg2rad(pipFlexionDeg), 0, 0]}>
              <RoundedBox
                args={[thickness * 0.82, thickness * 0.82, intermediateLength]}
                radius={thickness * 0.3}
                smoothness={3}
                position={[0, 0, intermediateLength / 2]}
                castShadow
              >
                <meshStandardMaterial {...CARBON_MATERIAL} />
              </RoundedBox>
              {showJointAxes && (
                <Line
                  points={[[0, 0, 0], [0, 0, intermediateLength]]}
                  color={SKELETON_COLOR}
                  lineWidth={1.5}
                />
              )}

              <group position={[0, 0, intermediateLength]}>
                <JointMarker
                  radius={thickness * 0.38}
                  length={thickness * 1.1}
                  showAxes={showJointAxes}
                />
                {/* DIP flexion */}
                <group rotation={[deg2rad(dipFlexionDeg), 0, 0]}>
                  <RoundedBox
                    args={[thickness * 0.65, thickness * 0.65, distalLength]}
                    radius={thickness * 0.25}
                    smoothness={3}
                    position={[0, 0, distalLength / 2]}
                    castShadow
                  >
                    <meshStandardMaterial {...CARBON_MATERIAL} />
                  </RoundedBox>
                  {showJointAxes && (
                    <Line
                      points={[[0, 0, 0], [0, 0, distalLength]]}
                      color={SKELETON_COLOR}
                      lineWidth={1.5}
                    />
                  )}
                  {/* Fingertip silicone pad -- flattened sphere on the palmar face */}
                  <mesh
                    position={[0, -thickness * 0.22, distalLength * 0.88]}
                    scale={[0.85, 0.55, 1.1]}
                    castShadow
                  >
                    <sphereGeometry args={[thickness * 0.38, 12, 10]} />
                    <meshStandardMaterial {...SILICONE_PAD_MATERIAL} />
                  </mesh>
                </group>
              </group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
}
