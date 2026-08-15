import { Line, RoundedBox } from "@react-three/drei";

import { JointMarker } from "./JointMarker";
import { CARBON_MATERIAL, SILICONE_PAD_MATERIAL, deg2rad } from "./materials";

const SKELETON_COLOR = "#f2f6fb";

export interface ThumbRigProps {
  basePosition: [number, number, number];
  baseRotation: [number, number, number];
  metacarpalLength: number;
  proximalLength: number;
  distalLength: number;
  thickness: number;
  cmcRotationDeg: number;
  cmcFlexionDeg: number;
  mcpFlexionDeg: number;
  ipFlexionDeg: number;
  showJointAxes?: boolean;
}

/** 4-DoF thumb subsystem -- CMC rotation (circumduction, the axis that
 * enables true opposition) + CMC flexion, then MCP and IP flexion across
 * the thumb's two phalanges (anatomically there's no middle phalanx). Its
 * own distinct base orientation is what gives it an opposable relationship
 * to the fingers rather than curling the same way they do. */
export function ThumbRig({
  basePosition,
  baseRotation,
  metacarpalLength,
  proximalLength,
  distalLength,
  thickness,
  cmcRotationDeg,
  cmcFlexionDeg,
  mcpFlexionDeg,
  ipFlexionDeg,
  showJointAxes = false,
}: ThumbRigProps) {
  return (
    <group position={basePosition} rotation={baseRotation}>
      <JointMarker radius={thickness * 0.5} length={thickness * 1.4} showAxes={showJointAxes} />
      {/* CMC rotation: circumduction around the palm-normal axis */}
      <group rotation={[0, deg2rad(cmcRotationDeg), 0]}>
        {/* CMC flexion */}
        <group rotation={[deg2rad(cmcFlexionDeg), 0, 0]}>
          <RoundedBox
            args={[thickness * 0.9, thickness * 0.9, metacarpalLength]}
            radius={thickness * 0.3}
            smoothness={3}
            position={[0, 0, metacarpalLength / 2]}
            castShadow
          >
            <meshStandardMaterial {...CARBON_MATERIAL} />
          </RoundedBox>
          {showJointAxes && (
            <Line points={[[0, 0, 0], [0, 0, metacarpalLength]]} color={SKELETON_COLOR} lineWidth={1.5} />
          )}

          <group position={[0, 0, metacarpalLength]}>
            <JointMarker
              radius={thickness * 0.42}
              length={thickness * 1.2}
              showAxes={showJointAxes}
            />
            {/* MCP flexion */}
            <group rotation={[deg2rad(mcpFlexionDeg), 0, 0]}>
              <RoundedBox
                args={[thickness * 0.8, thickness * 0.8, proximalLength]}
                radius={thickness * 0.28}
                smoothness={3}
                position={[0, 0, proximalLength / 2]}
                castShadow
              >
                <meshStandardMaterial {...CARBON_MATERIAL} />
              </RoundedBox>
              {showJointAxes && (
                <Line
                  points={[[0, 0, 0], [0, 0, proximalLength]]}
                  color={SKELETON_COLOR}
                  lineWidth={1.5}
                />
              )}

              <group position={[0, 0, proximalLength]}>
                <JointMarker
                  radius={thickness * 0.38}
                  length={thickness * 1.1}
                  showAxes={showJointAxes}
                />
                {/* IP flexion */}
                <group rotation={[deg2rad(ipFlexionDeg), 0, 0]}>
                  <RoundedBox
                    args={[thickness * 0.68, thickness * 0.68, distalLength]}
                    radius={thickness * 0.24}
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
                  <mesh
                    position={[0, -thickness * 0.24, distalLength * 0.88]}
                    scale={[0.9, 0.6, 1.1]}
                    castShadow
                  >
                    <sphereGeometry args={[thickness * 0.4, 12, 10]} />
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
