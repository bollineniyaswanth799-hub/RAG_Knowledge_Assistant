import { useEffect, useRef } from "react";

const NODE_COUNT = 150;

function createBrainNodes() {
  const nodes = [];
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));

  for (let index = 0; index < NODE_COUNT; index += 1) {
    const side = index % 2 === 0 ? -1 : 1;
    const localIndex = Math.floor(index / 2);
    const count = Math.ceil(NODE_COUNT / 2);
    const y = 1 - (localIndex / (count - 1)) * 2;
    const radius = Math.sqrt(1 - y * y);
    const angle = goldenAngle * localIndex;
    const x = radius * Math.cos(angle);
    const z = radius * Math.sin(angle);

    nodes.push({
      x: side * 0.3 + x * 0.34,
      y: y * 0.57,
      z: z * 0.39,
      side,
    });
  }

  return nodes;
}

function createEdges(nodes) {
  const edges = [];
  for (let index = 0; index < nodes.length; index += 1) {
    const nearest = nodes
      .map((node, target) => {
        if (target <= index) return null;
        const other = nodes[target];
        const distance =
          (node.x - other.x) ** 2 +
          (node.y - other.y) ** 2 +
          (node.z - other.z) ** 2;
        return { target, distance };
      })
      .filter(Boolean)
      .sort((left, right) => left.distance - right.distance)
      .slice(0, 5);

    nearest.forEach(({ target, distance }) => {
      if (distance < 0.22) edges.push({ from: index, to: target });
    });
  }
  return edges;
}

export default function BrainVisual({ className = "" }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return undefined;

    const nodes = createBrainNodes();
    const edges = createEdges(nodes);
    const particles = Array.from({ length: 34 }, (_, index) => ({
      edge: (index * 17) % edges.length,
      offset: (index * 0.173) % 1,
      speed: 0.08 + ((index * 7) % 9) * 0.008,
    }));
    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    );
    let frameId;
    let width = 0;
    let height = 0;
    let pixelRatio = 1;

    function resize() {
      const bounds = canvas.getBoundingClientRect();
      width = bounds.width;
      height = bounds.height;
      pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * pixelRatio);
      canvas.height = Math.round(height * pixelRatio);
      context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    }

    function render(time = 0) {
      context.clearRect(0, 0, width, height);
      if (!width || !height) return;

      const centerX = width * 0.5;
      const centerY = height * 0.48;
      const scale = Math.min(width * 0.43, height * 0.43);
      const rotation = reducedMotion.matches ? 0.18 : time * 0.00016;
      const tilt = -0.12 + Math.sin(rotation * 1.7) * 0.045;
      const zoom = reducedMotion.matches ? 1 : 1 + Math.sin(time * 0.0007) * 0.025;
      const sinY = Math.sin(rotation);
      const cosY = Math.cos(rotation);
      const sinX = Math.sin(tilt);
      const cosX = Math.cos(tilt);
      const projected = nodes.map((node) => {
        const rotatedX = node.x * cosY - node.z * sinY;
        const rotatedZ = node.x * sinY + node.z * cosY;
        const rotatedY = node.y * cosX - rotatedZ * sinX;
        const depth = node.y * sinX + rotatedZ * cosX;
        const perspective = 1 / (1.25 - depth * 0.28);
        return {
          x: centerX + rotatedX * scale * zoom * perspective,
          y: centerY - rotatedY * scale * zoom * perspective,
          depth,
          perspective,
        };
      });

      const glow = context.createRadialGradient(
        centerX,
        centerY,
        2,
        centerX,
        centerY,
        scale * 1.1,
      );
      glow.addColorStop(0, "rgba(36, 155, 255, 0.25)");
      glow.addColorStop(0.55, "rgba(24, 105, 223, 0.1)");
      glow.addColorStop(1, "rgba(11, 23, 48, 0)");
      context.fillStyle = glow;
      context.fillRect(0, 0, width, height);

      edges.forEach(({ from, to }, index) => {
        const start = projected[from];
        const end = projected[to];
        const depth = (start.depth + end.depth) * 0.5;
        const pulse = reducedMotion.matches
          ? 0.16
          : 0.12 + (Math.sin(time * 0.0016 + index * 0.47) + 1) * 0.11;
        context.beginPath();
        context.moveTo(start.x, start.y);
        context.lineTo(end.x, end.y);
        context.strokeStyle =
          depth > 0
            ? `rgba(62, 208, 255, ${pulse + depth * 0.1})`
            : `rgba(46, 117, 244, ${pulse * 0.62})`;
        context.lineWidth = depth > 0 ? 0.85 : 0.55;
        context.stroke();
      });

      particles.forEach((particle) => {
        const edge = edges[particle.edge];
        if (!edge) return;
        const start = projected[edge.from];
        const end = projected[edge.to];
        const progress = (particle.offset + time * particle.speed * 0.001) % 1;
        const x = start.x + (end.x - start.x) * progress;
        const y = start.y + (end.y - start.y) * progress;
        context.beginPath();
        context.arc(x, y, 1.3 + Math.sin(progress * Math.PI) * 1.2, 0, Math.PI * 2);
        context.fillStyle = "rgba(151, 246, 255, 0.92)";
        context.shadowBlur = 12;
        context.shadowColor = "#36d8ff";
        context.fill();
      });
      context.shadowBlur = 0;

      projected.forEach((point, index) => {
        const size = point.depth > 0 ? 1.5 : 1;
        context.beginPath();
        context.arc(point.x, point.y, size, 0, Math.PI * 2);
        context.fillStyle =
          nodes[index].side < 0
            ? "rgba(103, 191, 255, 0.85)"
            : "rgba(89, 231, 255, 0.92)";
        context.shadowBlur = point.depth > 0 ? 9 : 4;
        context.shadowColor = "#32baff";
        context.fill();
      });
      context.shadowBlur = 0;

      if (!reducedMotion.matches) {
        frameId = window.requestAnimationFrame(render);
      }
    }

    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(canvas);
    render();

    return () => {
      window.cancelAnimationFrame(frameId);
      observer.disconnect();
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className={className}
      aria-hidden="true"
    />
  );
}
