/** Projeção 3D → tela usada pelo gráfico de dispersão 3D (Spec 0061). */

export type Vec3 = [number, number, number];

/** Ângulos em graus: `yaw` gira em volta do eixo vertical, `pitch` inclina. */
export type View = { yaw: number; pitch: number; zoom: number };

/** Distância da câmera, em meias arestas do cubo; dá uma perspectiva leve. */
const CAMERA = 6;

/** Gira o ponto; no resultado, `z` maior significa mais perto de quem olha. */
export function rotate([x, y, z]: Vec3, { yaw, pitch }: View): Vec3 {
  const a = (yaw * Math.PI) / 180;
  const b = (pitch * Math.PI) / 180;
  const x1 = x * Math.cos(a) + z * Math.sin(a);
  const z1 = z * Math.cos(a) - x * Math.sin(a);
  return [x1, y * Math.cos(b) - z1 * Math.sin(b), y * Math.sin(b) + z1 * Math.cos(b)];
}

/** Posição na tela de um ponto do cubo [-1, 1]³ desenhado numa área `width × height`. */
export function project(point: Vec3, view: View, width: number, height: number) {
  const [x, y, z] = rotate(point, view);
  const scale = CAMERA / (CAMERA - z);
  const unit = (Math.min(width, height) / 3.9) * view.zoom;
  return {
    x: width / 2 + x * scale * unit,
    y: height / 2 - y * scale * unit,
    depth: z,
    scale,
  };
}
