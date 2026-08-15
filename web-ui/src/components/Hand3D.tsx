import { useRef, useState } from "react";

import { OrbitControls, Grid, RoundedBox } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";

import { FingerRig } from "./hand/FingerRig";
import { PALM_MATERIAL } from "./hand/materials";
import { ThumbRig } from "./hand/ThumbRig";
import { WristRig } from "./hand/WristRig";
import type { JointStateMessage } from "../types/messages";
import { useMyoLinkState } from "../ws/useMyoLinkState";

// Client-side render-rate smoothing: hand-plant already slews joint targets
// server-side (CLAUDE.md sec 2.5), but WS messages arrive at the feature
// window's hop cadence (~50ms) while the scene renders at 60fps -- this
// exponential smoothing interpolates between updates so motion doesn't
// visibly step, complementing (not replacing) the backend's own actuator
// dynamics.
const SMOOTHING_TAU_S = 0.08;

// useFrame can fire far faster than the display refresh rate in some
// environments (e.g. automated/CDP-driven browsers without vsync
// throttling) -- calling setState unconditionally on every invocation
// would drive React re-renders at that same uncapped rate, starving the
// browser of any chance to actually paint. The smoothed vector itself is
// still updated every real frame (held in a ref); only the React state
// update that triggers a re-render is throttled to this interval.
const RENDER_INTERVAL_S = 1 / 30;

// Flat 24-element layout mirrors hand_plant/postures.py's flatten() order
// exactly, so this file and the backend can be cross-referenced directly:
// [wrist x4, thumb x4, index x4, middle x4, ring x4, pinky x4].
// Matches hand-plant's GraspClass.REST posture (dip = pip * 0.66 coupling
// ratio) -- shown before the first live joint_state message arrives.
const REST_VECTOR: number[] = [
  0, 0, 0, 0, // wrist
  10, 15, 10, 5, // thumb
  15, 0, 10, 6.6, // index
  15, 0, 10, 6.6, // middle
  15, 0, 10, 6.6, // ring
  15, 0, 10, 6.6, // pinky
];

function fingerSlice(v: number[], base: number) {
  return {
    mcpFlexionDeg: v[base],
    mcpAbductionDeg: v[base + 1],
    pipFlexionDeg: v[base + 2],
    dipFlexionDeg: v[base + 3],
  };
}

function extractTargetVector(js: JointStateMessage | null): number[] {
  if (!js) return REST_VECTOR;
  const w = js.wrist;
  const t = js.thumb;
  const f = (finger?: JointStateMessage["index"]) => [
    finger?.mcpFlexionDeg ?? 0,
    finger?.mcpAbductionDeg ?? 0,
    finger?.pipFlexionDeg ?? 0,
    finger?.dipFlexionDeg ?? 0,
  ];
  return [
    w?.flexionDeg ?? 0,
    w?.gimbalDeg ?? 0,
    w?.pronationDeg ?? 0,
    w?.deviationDeg ?? 0,
    t?.cmcRotationDeg ?? 0,
    t?.cmcFlexionDeg ?? 0,
    t?.mcpFlexionDeg ?? 0,
    t?.ipFlexionDeg ?? 0,
    ...f(js.index),
    ...f(js.middle),
    ...f(js.ring),
    ...f(js.pinky),
  ];
}

function lerpVector(current: number[], target: number[], alpha: number): number[] {
  return current.map((v, i) => v + (target[i] - v) * alpha);
}

interface FingerSpec {
  name: string;
  basePosition: [number, number, number];
  baseSpreadDeg: number;
  proximalLength: number;
  intermediateLength: number;
  distalLength: number;
  thickness: number;
  vectorOffset: number;
}

// Order matches the flat vector's finger block order (index/middle/ring/pinky).
// Segment lengths sum to noticeably more than the old 2-segment model's
// totals (index 1.0+0.7=1.7, etc.) since a 3-phalanx finger needs more
// total reach to read as full-length against the same palm.
const FINGERS: FingerSpec[] = [
  { name: "index", basePosition: [-0.9, 0, 1.1], baseSpreadDeg: -6, proximalLength: 0.75, intermediateLength: 0.55, distalLength: 0.4, thickness: 0.26, vectorOffset: 8 },
  { name: "middle", basePosition: [-0.3, 0, 1.1], baseSpreadDeg: 0, proximalLength: 0.85, intermediateLength: 0.62, distalLength: 0.44, thickness: 0.26, vectorOffset: 12 },
  { name: "ring", basePosition: [0.3, 0, 1.1], baseSpreadDeg: 4, proximalLength: 0.75, intermediateLength: 0.55, distalLength: 0.4, thickness: 0.24, vectorOffset: 16 },
  { name: "pinky", basePosition: [0.85, 0, 1.05], baseSpreadDeg: 10, proximalLength: 0.6, intermediateLength: 0.42, distalLength: 0.32, thickness: 0.2, vectorOffset: 20 },
];

function HandRig({
  jointState,
  showJointAxes,
}: {
  jointState: JointStateMessage | null;
  showJointAxes: boolean;
}) {
  const [vector, setVector] = useState<number[]>(REST_VECTOR);
  const smoothedRef = useRef<number[]>(REST_VECTOR);
  const sinceRenderRef = useRef(0);

  useFrame((_, delta) => {
    const target = extractTargetVector(jointState);
    const alpha = 1 - Math.exp(-delta / SMOOTHING_TAU_S);
    smoothedRef.current = lerpVector(smoothedRef.current, target, alpha);

    sinceRenderRef.current += delta;
    if (sinceRenderRef.current >= RENDER_INTERVAL_S) {
      sinceRenderRef.current = 0;
      setVector(smoothedRef.current);
    }
  });

  return (
    <WristRig
      flexionDeg={vector[0]}
      gimbalDeg={vector[1]}
      pronationDeg={vector[2]}
      deviationDeg={vector[3]}
      showJointAxes={showJointAxes}
    >
      <RoundedBox args={[2.4, 0.35, 2.2]} radius={0.12} smoothness={3} castShadow receiveShadow>
        <meshStandardMaterial {...PALM_MATERIAL} />
      </RoundedBox>

      <ThumbRig
        basePosition={[-1.35, -0.02, 0.15]}
        baseRotation={[-0.06, -0.12, -0.96]}
        metacarpalLength={0.5}
        proximalLength={0.65}
        distalLength={0.5}
        thickness={0.32}
        cmcRotationDeg={vector[4]}
        cmcFlexionDeg={vector[5]}
        mcpFlexionDeg={vector[6]}
        ipFlexionDeg={vector[7]}
        showJointAxes={showJointAxes}
      />

      {FINGERS.map((finger) => {
        const joints = fingerSlice(vector, finger.vectorOffset);
        return (
          <FingerRig
            key={finger.name}
            basePosition={finger.basePosition}
            baseSpreadDeg={finger.baseSpreadDeg}
            proximalLength={finger.proximalLength}
            intermediateLength={finger.intermediateLength}
            distalLength={finger.distalLength}
            thickness={finger.thickness}
            mcpFlexionDeg={joints.mcpFlexionDeg}
            mcpAbductionDeg={joints.mcpAbductionDeg}
            pipFlexionDeg={joints.pipFlexionDeg}
            dipFlexionDeg={joints.dipFlexionDeg}
            showJointAxes={showJointAxes}
          />
        );
      })}
    </WristRig>
  );
}

export function Hand3D() {
  const { jointState } = useMyoLinkState();
  const [showJointAxes, setShowJointAxes] = useState(false);

  return (
    <div style={{ position: "relative", width: "100%", height: "100%" }}>
      <Canvas shadows camera={{ position: [3.5, 2.5, 4.5], fov: 45 }}>
        <color attach="background" args={["#0e1420"]} />
        <ambientLight intensity={0.7} />
        <directionalLight position={[4, 6, 3]} intensity={1.6} castShadow />
        <directionalLight position={[-3, 2, -4]} intensity={0.5} />
        <group rotation={[0, Math.PI, 0]}>
          <HandRig jointState={jointState} showJointAxes={showJointAxes} />
        </group>
        <Grid infiniteGrid position={[0, -0.6, 0]} cellColor="#2a3444" sectionColor="#3a4556" fadeDistance={20} />
        <OrbitControls enableDamping dampingFactor={0.1} minDistance={2} maxDistance={12} />
      </Canvas>
      <button className="axes-toggle" onClick={() => setShowJointAxes((v) => !v)}>
        {showJointAxes ? "Hide" : "Show"} joint axes
      </button>
    </div>
  );
}
