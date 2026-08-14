import { OrbitControls, Grid } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";

import { Finger } from "./Finger";
import { useMyoLinkState } from "../ws/useMyoLinkState";

// Matches hand-plant's GraspClass.REST posture -- shown before the first
// live joint_state message arrives.
const REST_POSTURE_DEG = [15, 10, 15, 10, 15, 10, 15, 10, 15, 10];

const SEGMENT_COLOR = "#8fa3b3";
const PALM_COLOR = "#5f7486";

interface FingerSpec {
  name: string;
  basePosition: [number, number, number];
  baseRotationZ: number;
  segment1Length: number;
  segment2Length: number;
  thickness: number;
}

// Order matches JointState.joint_angles_deg: thumb, index, middle, ring, pinky.
const FINGERS: FingerSpec[] = [
  { name: "thumb", basePosition: [-1.35, -0.02, 0.15], baseRotationZ: -55, segment1Length: 0.75, segment2Length: 0.6, thickness: 0.32 },
  { name: "index", basePosition: [-0.9, 0, 1.1], baseRotationZ: -6, segment1Length: 1.0, segment2Length: 0.7, thickness: 0.28 },
  { name: "middle", basePosition: [-0.3, 0, 1.1], baseRotationZ: 0, segment1Length: 1.1, segment2Length: 0.8, thickness: 0.28 },
  { name: "ring", basePosition: [0.3, 0, 1.1], baseRotationZ: 4, segment1Length: 1.0, segment2Length: 0.7, thickness: 0.26 },
  { name: "pinky", basePosition: [0.85, 0, 1.05], baseRotationZ: 10, segment1Length: 0.8, segment2Length: 0.55, thickness: 0.22 },
];

function HandRig({ angles }: { angles: number[] }) {
  return (
    <group>
      <mesh position={[0, 0, 0]} castShadow receiveShadow>
        <boxGeometry args={[2.4, 0.35, 2.2]} />
        <meshStandardMaterial color={PALM_COLOR} />
      </mesh>
      {FINGERS.map((finger, i) => (
        <Finger
          key={finger.name}
          basePosition={finger.basePosition}
          baseRotationZ={finger.baseRotationZ}
          segment1Length={finger.segment1Length}
          segment2Length={finger.segment2Length}
          thickness={finger.thickness}
          mcpDeg={angles[i * 2]}
          pipDeg={angles[i * 2 + 1]}
          color={SEGMENT_COLOR}
        />
      ))}
    </group>
  );
}

export function Hand3D() {
  const { jointState } = useMyoLinkState();
  const angles = jointState?.jointAnglesDeg ?? REST_POSTURE_DEG;

  return (
    <Canvas shadows camera={{ position: [3.5, 2.5, 4.5], fov: 45 }}>
      <color attach="background" args={["#0e1420"]} />
      <ambientLight intensity={0.5} />
      <directionalLight position={[4, 6, 3]} intensity={1.2} castShadow />
      <group rotation={[0, Math.PI, 0]}>
        <HandRig angles={angles} />
      </group>
      <Grid infiniteGrid position={[0, -0.6, 0]} cellColor="#2a3444" sectionColor="#3a4556" fadeDistance={20} />
      <OrbitControls enableDamping dampingFactor={0.1} minDistance={2} maxDistance={12} />
    </Canvas>
  );
}
