const deg2rad = (d: number) => (d * Math.PI) / 180;

interface FingerProps {
  basePosition: [number, number, number];
  baseRotationZ: number; // spread/abduction, degrees
  segment1Length: number;
  segment2Length: number;
  mcpDeg: number;
  pipDeg: number;
  thickness: number;
  color: string;
}

/** One finger: two segments hinged at MCP and PIP, flexing around the local
 * X axis so a positive angle curls the tip toward the palm (-Y). */
export function Finger({
  basePosition,
  baseRotationZ,
  segment1Length,
  segment2Length,
  mcpDeg,
  pipDeg,
  thickness,
  color,
}: FingerProps) {
  return (
    <group position={basePosition} rotation={[0, 0, deg2rad(baseRotationZ)]}>
      <group rotation={[deg2rad(mcpDeg), 0, 0]}>
        <mesh position={[0, 0, segment1Length / 2]} castShadow>
          <boxGeometry args={[thickness, thickness, segment1Length]} />
          <meshStandardMaterial color={color} />
        </mesh>
        <group position={[0, 0, segment1Length]}>
          <group rotation={[deg2rad(pipDeg), 0, 0]}>
            <mesh position={[0, 0, segment2Length / 2]} castShadow>
              <boxGeometry args={[thickness * 0.85, thickness * 0.85, segment2Length]} />
              <meshStandardMaterial color={color} />
            </mesh>
          </group>
        </group>
      </group>
    </group>
  );
}
