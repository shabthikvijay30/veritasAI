import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import {
  ARENA_EDGE_PAIRS,
  ARENA_NODE_CONFIGS,
  type ArenaEdgeId,
  type ArenaNodeId,
} from './arenaTypes'

interface ArenaEdgesProps {
  activeEdges: Set<ArenaEdgeId>
  highlightedEdgeId: ArenaEdgeId | null
  showTargetedEdges: boolean
  showFlowParticles: boolean
}

interface EdgeGeometryBundle {
  id: ArenaEdgeId
  from: ArenaNodeId
  to: ArenaNodeId
  curve: THREE.CatmullRomCurve3
  tubeGeometry: THREE.TubeGeometry
  sheathGeometry: THREE.TubeGeometry
  color: string
}

function buildGradientTubeGeometry(
  curve: THREE.CatmullRomCurve3,
  radius: number,
  fromColorHex: string,
  toColorHex: string,
): THREE.TubeGeometry {
  const geom = new THREE.TubeGeometry(curve, 36, radius, 8, false)
  const pos = geom.attributes.position
  const colors = new Float32Array(pos.count * 3)
  const c1 = new THREE.Color(fromColorHex)
  const c2 = new THREE.Color(toColorHex)
  const mixed = new THREE.Color()

  for (let i = 0; i < pos.count; i += 1) {
    const t = Math.min(1, Math.max(0, i / Math.max(1, pos.count - 1)))
    mixed.copy(c1).lerp(c2, t)
    colors[i * 3] = mixed.r
    colors[i * 3 + 1] = mixed.g
    colors[i * 3 + 2] = mixed.b
  }
  geom.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  return geom
}

export default function ArenaEdges({
  activeEdges,
  highlightedEdgeId,
  showTargetedEdges,
  showFlowParticles,
}: ArenaEdgesProps) {
  const particleMeshRef = useRef<THREE.InstancedMesh>(null)
  const dummy = useMemo(() => new THREE.Object3D(), [])

  const edgeBundles = useMemo<EdgeGeometryBundle[]>(() => {
    return ARENA_EDGE_PAIRS.filter(
      (pair) => !pair.conditional || showTargetedEdges,
    ).map((pair) => {
      const fromCfg = ARENA_NODE_CONFIGS[pair.from]
      const toCfg = ARENA_NODE_CONFIGS[pair.to]
      const start = new THREE.Vector3(
        fromCfg.position[0],
        fromCfg.position[1] - 0.35,
        fromCfg.position[2],
      )
      const end = new THREE.Vector3(
        toCfg.position[0],
        toCfg.position[1] + 0.85,
        toCfg.position[2],
      )

      const mid = start.clone().lerp(end, 0.5)
      if (pair.id === 'critical_analyst->targeted_research') {
        mid.y += 1.1
        mid.z += 1.1
      } else if (pair.id === 'targeted_research->critical_analyst') {
        mid.y -= 1.1
        mid.z += 1.1
      } else {
        mid.z += 0.65
      }

      const curve = new THREE.CatmullRomCurve3([start, mid, end])
      const tubeGeometry = buildGradientTubeGeometry(
        curve,
        0.045,
        fromCfg.accentColor,
        toCfg.accentColor,
      )
      const sheathGeometry = buildGradientTubeGeometry(
        curve,
        0.095,
        fromCfg.accentColor,
        toCfg.accentColor,
      )

      return {
        id: pair.id,
        from: pair.from,
        to: pair.to,
        curve,
        tubeGeometry,
        sheathGeometry,
        color: toCfg.accentColor,
      }
    })
  }, [showTargetedEdges])

  useEffect(() => {
    return () => {
      for (const bundle of edgeBundles) {
        bundle.tubeGeometry.dispose()
        bundle.sheathGeometry.dispose()
      }
    }
  }, [edgeBundles])

  const particlesPerEdge = 4
  const maxParticles = edgeBundles.length * particlesPerEdge

  useFrame((state) => {
    const mesh = particleMeshRef.current
    if (!mesh || !showFlowParticles) return

    const t = state.clock.elapsedTime
    let instanceIdx = 0

    for (const bundle of edgeBundles) {
      const isActive =
        activeEdges.has(bundle.id) || highlightedEdgeId === bundle.id
      const isHighlighted = highlightedEdgeId === bundle.id

      for (let p = 0; p < particlesPerEdge; p += 1) {
        if (!isActive) {
          dummy.scale.set(0, 0, 0)
          dummy.updateMatrix()
          mesh.setMatrixAt(instanceIdx, dummy.matrix)
          instanceIdx += 1
          continue
        }

        const speed = isHighlighted ? 0.55 : 0.35
        const u = (t * speed + p / particlesPerEdge) % 1
        const point = bundle.curve.getPointAt(u)
        dummy.position.copy(point)
        const s = isHighlighted ? 1.5 : 1.05
        dummy.scale.set(s, s, s)
        dummy.updateMatrix()
        mesh.setMatrixAt(instanceIdx, dummy.matrix)
        mesh.setColorAt(instanceIdx, new THREE.Color(bundle.color))
        instanceIdx += 1
      }
    }

    mesh.instanceMatrix.needsUpdate = true
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
  })

  return (
    <group>
      {edgeBundles.map((bundle) => {
        const isActive = activeEdges.has(bundle.id)
        const isHighlighted = highlightedEdgeId === bundle.id
        return (
          <group key={bundle.id}>
            <mesh geometry={bundle.tubeGeometry}>
              <meshBasicMaterial
                vertexColors
                transparent
                opacity={isHighlighted ? 1 : isActive ? 0.85 : 0.22}
              />
            </mesh>
            {(isActive || isHighlighted) && (
              <mesh geometry={bundle.sheathGeometry}>
                <meshBasicMaterial
                  vertexColors
                  transparent
                  opacity={isHighlighted ? 0.45 : 0.2}
                  blending={THREE.AdditiveBlending}
                  depthWrite={false}
                />
              </mesh>
            )}
          </group>
        )
      })}

      {showFlowParticles && maxParticles > 0 && (
        <instancedMesh
          ref={particleMeshRef}
          args={[undefined, undefined, maxParticles]}
        >
          <sphereGeometry args={[0.11, 10, 10]} />
          <meshBasicMaterial
            color="#ffffff"
            transparent
            opacity={0.92}
            blending={THREE.AdditiveBlending}
            depthWrite={false}
          />
        </instancedMesh>
      )}
    </group>
  )
}
