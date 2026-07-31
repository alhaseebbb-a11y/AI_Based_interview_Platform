"use client";

import { Canvas } from "@react-three/fiber";
import { Float, MeshDistortMaterial, Sphere } from "@react-three/drei";

function ListeningOrb() {
  return (
    <Float speed={1.4} rotationIntensity={0.6} floatIntensity={1.2}>
      <Sphere args={[1, 64, 64]} scale={1.15}>
        <MeshDistortMaterial
          color="#8b5cf6"
          attach="material"
          distort={0.35}
          speed={2}
          roughness={0.15}
        />
      </Sphere>
    </Float>
  );
}

export function SpatialScene() {
  return (
    <div className="h-48 overflow-hidden rounded-2xl border border-white/10 bg-slate-950/40">
      <Canvas camera={{ position: [0, 0, 4], fov: 45 }}>
        <ambientLight intensity={0.6} />
        <pointLight position={[4, 4, 4]} intensity={1.2} />
        <ListeningOrb />
      </Canvas>
    </div>
  );
}
