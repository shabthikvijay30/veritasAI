import { OrbitControls } from '@react-three/drei'
import { Canvas, useFrame } from '@react-three/fiber'
import {
  Component,
  type ReactNode,
  useEffect,
  useMemo,
  useRef,
} from 'react'
import * as THREE from 'three'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import ArenaEdges from './ArenaEdges'
import ArenaNodes from './ArenaNodes'
import {
  ARENA_NODE_CONFIGS,
  type ArenaEdgeId,
  type ArenaGraphState,
  type ArenaNodeId,
} from './arenaTypes'

export interface ArenaCanvasProps {
  graphState: ArenaGraphState
  selectedNodeId: ArenaNodeId | null
  highlightedEdgeId: ArenaEdgeId | null
  focusTarget: ArenaNodeId | null
  resetSignal: number
  showLabels: boolean
  showFlowParticles: boolean
  onSelectNode: (id: ArenaNodeId | null) => void
}

const DEFAULT_CAMERA_POS = new THREE.Vector3(0, 1.5, 23.5)
const DEFAULT_TARGET = new THREE.Vector3(0, 1.0, 0)

class WebGLErrorBoundary extends Component<
  { children: ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: ReactNode }) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError(): { hasError: boolean } {
    return { hasError: true }
  }

  componentDidCatch(): void {
    // Handled gracefully by fallback UI
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex h-full w-full flex-col items-center justify-center bg-[#060A14] p-6 text-center text-slate-300">
          <p className="text-sm font-semibold text-white">
            3D WebGL Renderer Unavailable
          </p>
          <p className="mt-1 max-w-md text-xs text-slate-400">
            Your browser or environment could not initialize a WebGL context.
            Switch to Classic Monitor above to view live agent progress.
          </p>
        </div>
      )
    }
    return this.props.children
  }
}

function AmbientDust() {
  const pointsRef = useRef<THREE.Points>(null)

  const geometry = useMemo(() => {
    const count = 140
    const positions = new Float32Array(count * 3)
    for (let i = 0; i < count; i += 1) {
      positions[i * 3] = (((i * 73) % 100) / 100 - 0.5) * 34
      positions[i * 3 + 1] = (((i * 37) % 100) / 100 - 0.5) * 30
      positions[i * 3 + 2] = (((i * 97) % 100) / 100 - 0.5) * 20 - 4
    }
    const geom = new THREE.BufferGeometry()
    geom.setAttribute('position', new THREE.BufferAttribute(positions, 3))
    return geom
  }, [])

  useEffect(() => {
    return () => {
      geometry.dispose()
    }
  }, [geometry])

  useFrame((state) => {
    if (pointsRef.current) {
      pointsRef.current.rotation.y = state.clock.elapsedTime * 0.015
    }
  })

  return (
    <points ref={pointsRef} geometry={geometry}>
      <pointsMaterial
        color="#38bdf8"
        size={0.08}
        transparent
        opacity={0.35}
        depthWrite={false}
      />
    </points>
  )
}

function PerspectiveGridFloor() {
  return (
    <group position={[0, -12.6, 0]}>
      <gridHelper args={[64, 48, '#1d4ed8', '#0f294a']} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]}>
        <planeGeometry args={[64, 64]} />
        <meshBasicMaterial color="#071226" transparent opacity={0.45} />
      </mesh>
    </group>
  )
}

function CameraController({
  focusTarget,
  resetSignal,
}: {
  focusTarget: ArenaNodeId | null
  resetSignal: number
}) {
  const controlsRef = useRef<OrbitControlsImpl>(null)
  const desiredTargetRef = useRef(DEFAULT_TARGET.clone())
  const desiredCamRef = useRef<THREE.Vector3 | null>(null)

  useEffect(() => {
    if (focusTarget && ARENA_NODE_CONFIGS[focusTarget]) {
      const pos = ARENA_NODE_CONFIGS[focusTarget].position
      desiredTargetRef.current.set(pos[0], pos[1], pos[2])
      desiredCamRef.current = new THREE.Vector3(pos[0], pos[1] + 1.2, pos[2] + 9.5)
    }
  }, [focusTarget])

  useEffect(() => {
    if (resetSignal > 0) {
      desiredTargetRef.current.copy(DEFAULT_TARGET)
      desiredCamRef.current = DEFAULT_CAMERA_POS.clone()
    }
  }, [resetSignal])

  useFrame((state, delta) => {
    const controls = controlsRef.current
    if (!controls) return
    const step = Math.min(1, delta * 4.5)
    controls.target.lerp(desiredTargetRef.current, step)

    if (desiredCamRef.current) {
      state.camera.position.lerp(desiredCamRef.current, step)
      if (state.camera.position.distanceTo(desiredCamRef.current) < 0.08) {
        desiredCamRef.current = null
      }
    }
    controls.update()
  })

  return (
    <OrbitControls
      ref={controlsRef}
      enableDamping
      dampingFactor={0.07}
      minDistance={6}
      maxDistance={42}
      maxPolarAngle={Math.PI * 0.62}
      onStart={() => {
        desiredCamRef.current = null
      }}
    />
  )
}

export default function ArenaCanvas({
  graphState,
  selectedNodeId,
  highlightedEdgeId,
  focusTarget,
  resetSignal,
  showLabels,
  showFlowParticles,
  onSelectNode,
}: ArenaCanvasProps) {
  return (
    <WebGLErrorBoundary>
      <Canvas
        camera={{
          position: [
            DEFAULT_CAMERA_POS.x,
            DEFAULT_CAMERA_POS.y,
            DEFAULT_CAMERA_POS.z,
          ],
          fov: 48,
          near: 0.1,
          far: 120,
        }}
        dpr={[1, 2]}
        onPointerMissed={() => onSelectNode(null)}
        gl={{ antialias: true, powerPreference: 'high-performance' }}
      >
        <color attach="background" args={['#060A14']} />
        <fog attach="fog" args={['#060A14', 24, 58]} />

        <ambientLight intensity={0.48} />
        <directionalLight position={[12, 18, 16]} intensity={1.1} color="#e2e8f0" />
        <pointLight position={[-12, 8, 8]} intensity={0.85} color="#22d3ee" />
        <pointLight position={[12, -4, 8]} intensity={0.75} color="#a855f7" />

        <AmbientDust />
        <PerspectiveGridFloor />

        <ArenaEdges
          activeEdges={graphState.activeEdges}
          highlightedEdgeId={highlightedEdgeId}
          showTargetedEdges={graphState.triggeredTargetedResearch}
          showFlowParticles={showFlowParticles}
        />

        <ArenaNodes
          nodes={graphState.nodes}
          selectedNodeId={selectedNodeId}
          showLabels={showLabels}
          verdict={graphState.verdict}
          confidence={graphState.confidence}
          onSelectNode={(id) => onSelectNode(id)}
        />

        <CameraController focusTarget={focusTarget} resetSignal={resetSignal} />
      </Canvas>
    </WebGLErrorBoundary>
  )
}
