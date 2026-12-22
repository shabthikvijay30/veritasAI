import { Html } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import type { VerdictType } from '../../types/investigation'
import {
  ARENA_NODE_CONFIGS,
  type ArenaNodeConfig,
  type ArenaNodeId,
  type ArenaNodeState,
  verdictAccentColor,
} from './arenaTypes'

interface ArenaNodesProps {
  nodes: Record<ArenaNodeId, ArenaNodeState>
  selectedNodeId: ArenaNodeId | null
  showLabels: boolean
  verdict: VerdictType | null
  confidence: number | null
  onSelectNode: (id: ArenaNodeId) => void
}

function createSoftConeMaterial(colorHex: string): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uColor: { value: new THREE.Color(colorHex) },
      uOpacity: { value: 0.24 },
    },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      uniform float uOpacity;
      varying vec2 vUv;
      void main() {
        float fade = pow(vUv.y, 1.8) * (1.0 - smoothstep(0.88, 1.0, vUv.y) * 0.35);
        gl_FragColor = vec4(uColor, uOpacity * fade);
      }
    `,
  })
}

function NodeIcon({
  id,
  accent,
  secondary,
  isRunning,
}: {
  id: ArenaNodeId
  accent: string
  secondary: string
  isRunning: boolean
}) {
  const iconRef = useRef<THREE.Group>(null)
  const scaleBeamRef = useRef<THREE.Group>(null)

  useFrame((state) => {
    const t = state.clock.elapsedTime
    if (iconRef.current) {
      iconRef.current.position.y = Math.sin(t * (isRunning ? 3.2 : 1.6)) * 0.12
      if (id === 'merge_evidence' || id === 'critical_analyst') {
        iconRef.current.rotation.y = t * (isRunning ? 1.1 : 0.45)
      } else if (id === 'normalize_claim' || id === 'targeted_research') {
        iconRef.current.rotation.y = Math.sin(t * 0.8) * 0.35
      }
    }
    if (scaleBeamRef.current && id === 'judge') {
      scaleBeamRef.current.rotation.z =
        Math.sin(t * (isRunning ? 2.6 : 1.1)) * 0.12
    }
  })

  switch (id) {
    case 'normalize_claim':
      return (
        <group ref={iconRef}>
          <mesh>
            <boxGeometry args={[0.92, 1.1, 0.22]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.65}
              metalness={0.4}
              roughness={0.25}
            />
          </mesh>
          <mesh position={[0, 0.18, 0.14]}>
            <boxGeometry args={[0.56, 0.08, 0.04]} />
            <meshBasicMaterial color={secondary} />
          </mesh>
          <mesh position={[0, -0.02, 0.14]}>
            <boxGeometry args={[0.56, 0.08, 0.04]} />
            <meshBasicMaterial color={secondary} />
          </mesh>
          <mesh position={[-0.1, -0.22, 0.14]}>
            <boxGeometry args={[0.36, 0.08, 0.04]} />
            <meshBasicMaterial color={secondary} />
          </mesh>
        </group>
      )

    case 'pro_researcher':
    case 'con_researcher':
      return (
        <group ref={iconRef} rotation={[0, 0, -0.25]}>
          <mesh>
            <torusGeometry args={[0.48, 0.09, 16, 36]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.8}
              metalness={0.5}
              roughness={0.2}
            />
          </mesh>
          <mesh>
            <cylinderGeometry args={[0.44, 0.44, 0.06, 24]} />
            <meshStandardMaterial
              color={secondary}
              transparent
              opacity={0.32}
              emissive={secondary}
              emissiveIntensity={0.45}
            />
          </mesh>
          <mesh position={[0, -0.78, 0]}>
            <cylinderGeometry args={[0.07, 0.09, 0.65, 16]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.55}
              metalness={0.6}
              roughness={0.25}
            />
          </mesh>
        </group>
      )

    case 'merge_evidence':
      return (
        <group ref={iconRef}>
          <mesh>
            <octahedronGeometry args={[0.55, 0]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.8}
              metalness={0.4}
              roughness={0.2}
            />
          </mesh>
          <mesh rotation={[Math.PI / 3, 0, 0]}>
            <torusGeometry args={[0.82, 0.05, 12, 42]} />
            <meshStandardMaterial
              color={secondary}
              emissive={secondary}
              emissiveIntensity={0.9}
            />
          </mesh>
          <mesh rotation={[-Math.PI / 3, Math.PI / 4, 0]}>
            <torusGeometry args={[0.82, 0.05, 12, 42]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.9}
            />
          </mesh>
        </group>
      )

    case 'critical_analyst':
      return (
        <group ref={iconRef}>
          <mesh position={[-0.22, 0, 0]}>
            <sphereGeometry args={[0.44, 16, 16]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.6}
              wireframe
            />
          </mesh>
          <mesh position={[0.22, 0, 0]}>
            <sphereGeometry args={[0.44, 16, 16]} />
            <meshStandardMaterial
              color={secondary}
              emissive={secondary}
              emissiveIntensity={0.6}
              wireframe
            />
          </mesh>
          <mesh>
            <sphereGeometry args={[0.24, 20, 20]} />
            <meshBasicMaterial color="#f5d0fe" />
          </mesh>
        </group>
      )

    case 'targeted_research':
      return (
        <group ref={iconRef}>
          <mesh>
            <coneGeometry args={[0.52, 0.95, 6]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.75}
              wireframe
            />
          </mesh>
          <mesh>
            <torusGeometry args={[0.68, 0.045, 12, 32]} />
            <meshBasicMaterial color={secondary} />
          </mesh>
        </group>
      )

    case 'judge':
      return (
        <group ref={iconRef}>
          <mesh position={[0, -0.05, 0]}>
            <cylinderGeometry args={[0.06, 0.1, 1.0, 16]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.7}
              metalness={0.6}
              roughness={0.2}
            />
          </mesh>
          <group ref={scaleBeamRef} position={[0, 0.4, 0]}>
            <mesh>
              <boxGeometry args={[1.35, 0.07, 0.07]} />
              <meshStandardMaterial
                color={secondary}
                emissive={accent}
                emissiveIntensity={0.8}
              />
            </mesh>
            <mesh position={[-0.6, -0.28, 0]}>
              <coneGeometry args={[0.22, 0.14, 16]} />
              <meshStandardMaterial
                color={accent}
                emissive={accent}
                emissiveIntensity={0.7}
              />
            </mesh>
            <mesh position={[0.6, -0.28, 0]}>
              <coneGeometry args={[0.22, 0.14, 16]} />
              <meshStandardMaterial
                color={accent}
                emissive={accent}
                emissiveIntensity={0.7}
              />
            </mesh>
          </group>
        </group>
      )

    case 'final_verdict':
      return (
        <group ref={iconRef}>
          <mesh>
            <boxGeometry args={[3.4, 0.56, 0.95]} />
            <meshStandardMaterial
              color={accent}
              emissive={accent}
              emissiveIntensity={0.85}
              metalness={0.35}
              roughness={0.2}
            />
          </mesh>
        </group>
      )
  }
}

function ArenaNodePedestal({
  config,
  nodeState,
  isSelected,
  showLabels,
  verdict,
  confidence,
  onSelect,
}: {
  config: ArenaNodeConfig
  nodeState: ArenaNodeState
  isSelected: boolean
  showLabels: boolean
  verdict: VerdictType | null
  confidence: number | null
  onSelect: (id: ArenaNodeId) => void
}) {
  const ringRef = useRef<THREE.Mesh>(null)
  const isRunning = nodeState.status === 'RUNNING'
  const isCompleted = nodeState.status === 'COMPLETED'
  const isFailed = nodeState.status === 'FAILED'
  const isWarning = nodeState.status === 'WARNING'

  const accent = useMemo(() => {
    if (config.id === 'final_verdict') return verdictAccentColor(verdict)
    if (isFailed) return '#ef4444'
    if (isWarning) return '#f59e0b'
    return config.accentColor
  }, [config.accentColor, config.id, isFailed, isWarning, verdict])

  const coneMaterial = useMemo(() => createSoftConeMaterial(accent), [accent])

  useEffect(() => {
    return () => {
      coneMaterial.dispose()
    }
  }, [coneMaterial])

  useFrame((state) => {
    const t = state.clock.elapsedTime
    if (ringRef.current) {
      const pulse = isRunning
        ? 1 + Math.sin(t * 5) * 0.08
        : isSelected
          ? 1.07
          : 1
      ringRef.current.scale.set(pulse, pulse, 1)
    }
  })

  if (!nodeState.visible) return null

  const liftY = isRunning || isSelected ? 0.22 : 0
  const statusBadgeColor = isRunning
    ? 'border-cyan-400/50 bg-cyan-500/20 text-cyan-200'
    : isCompleted
      ? 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200'
      : isFailed
        ? 'border-rose-400/50 bg-rose-500/20 text-rose-200'
        : isWarning
          ? 'border-amber-400/50 bg-amber-500/20 text-amber-200'
          : 'border-slate-600/50 bg-slate-800/70 text-slate-300'

  const confPct =
    confidence !== null
      ? `${Math.round(confidence <= 1 ? confidence * 100 : confidence)}%`
      : null

  return (
    <group
      position={[config.position[0], config.position[1] + liftY, config.position[2]]}
      onClick={(e) => {
        e.stopPropagation()
        onSelect(config.id)
      }}
    >
      {/* Soft downward holographic light cone */}
      <mesh position={[0, -1.35, 0]} material={coneMaterial}>
        <cylinderGeometry args={[0.95, 1.85, 2.2, 32, 1, true]} />
      </mesh>

      {/* Pedestal disc & glowing ring */}
      <mesh position={[0, -0.35, 0]}>
        <cylinderGeometry args={[1.25, 1.4, 0.14, 36]} />
        <meshStandardMaterial
          color="#0f172a"
          metalness={0.7}
          roughness={0.3}
        />
      </mesh>
      <mesh
        ref={ringRef}
        position={[0, -0.27, 0]}
        rotation={[-Math.PI / 2, 0, 0]}
      >
        <ringGeometry args={[1.12, 1.32, 48]} />
        <meshBasicMaterial
          color={accent}
          transparent
          opacity={isRunning || isSelected ? 0.95 : isCompleted ? 0.72 : 0.4}
          side={THREE.DoubleSide}
        />
      </mesh>

      {/* Subtle halo glow behind 3D icon */}
      <mesh position={[0, 0.55, -0.15]}>
        <sphereGeometry args={[0.9, 16, 16]} />
        <meshBasicMaterial
          color={accent}
          transparent
          opacity={isRunning ? 0.16 : 0.08}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
        />
      </mesh>

      {/* Floating 3D Icon */}
      <group position={[0, 0.65, 0]}>
        <NodeIcon
          id={config.id}
          accent={accent}
          secondary={config.secondaryColor}
          isRunning={isRunning}
        />
      </group>

      {/* Crisp HTML Label Card positioned cleanly below pedestal */}
      {showLabels && (
        <Html
          position={[0, -1.15, 0]}
          center
          distanceFactor={17}
          zIndexRange={[10, 0]}
        >
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation()
              onSelect(config.id)
            }}
            className={`group flex min-w-[165px] flex-col items-center rounded-xl border px-3 py-1.5 text-center shadow-lg backdrop-blur-md transition-all ${
              isSelected
                ? 'border-cyan-400 bg-slate-900/95 ring-2 ring-cyan-400/40'
                : 'border-slate-700/80 bg-slate-950/88 hover:border-slate-500'
            }`}
          >
            <span className="whitespace-nowrap text-[11px] font-semibold tracking-wide text-slate-100">
              {config.id === 'final_verdict' && verdict
                ? `Verdict: ${verdict}${confPct ? ` (${confPct})` : ''}`
                : config.label}
            </span>
            <span
              className={`mt-1 rounded-full border px-2 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider ${statusBadgeColor}`}
            >
              {nodeState.status}
            </span>
          </button>
        </Html>
      )}
    </group>
  )
}

export default function ArenaNodes({
  nodes,
  selectedNodeId,
  showLabels,
  verdict,
  confidence,
  onSelectNode,
}: ArenaNodesProps) {
  return (
    <group>
      {(Object.keys(ARENA_NODE_CONFIGS) as ArenaNodeId[]).map((id) => (
        <ArenaNodePedestal
          key={id}
          config={ARENA_NODE_CONFIGS[id]}
          nodeState={nodes[id]}
          isSelected={selectedNodeId === id}
          showLabels={showLabels}
          verdict={verdict}
          confidence={confidence}
          onSelect={onSelectNode}
        />
      ))}
    </group>
  )
}
