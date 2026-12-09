import { useEffect, useRef } from "react";
import "./ScrollBackground.css";

const clamp = (value, min, max) => Math.min(Math.max(value, min), max);

const ScrollBackground = ({
  image,
  initialHeight = 100,
  finalHeight = 50,
  scrollDistance = initialHeight - finalHeight,
  zoomStart = 1.6,
  zoomEnd = 1,
  children,
}) => {
  const wrapperRef = useRef(null);
  const frameRef = useRef(null);
  const imageRef = useRef(null);

  useEffect(() => {
    let frameId = 0;

    const update = () => {
      frameId = 0;

      const wrapper = wrapperRef.current;
      const frame = frameRef.current;
      const img = imageRef.current;
      img.src = "../../public/logo.png";
      if (!wrapper || !frame || !img) return;

      const viewportHeight = window.innerHeight;
      const startHeight = (initialHeight / 100) * viewportHeight;
      const endHeight = (finalHeight / 100) * viewportHeight;
      const distance =
        (Math.max(scrollDistance, 0.001) / 100) * viewportHeight;

      const progress = clamp(
        -wrapper.getBoundingClientRect().top / distance,
        0,
        1
      );

      const height = startHeight + (endHeight - startHeight) * progress;
      const zoom = zoomStart + (zoomEnd - zoomStart) * progress;

      frame.style.height = `${height}px`;
      img.style.transform = `scale(${zoom})`;
    };

    const onScroll = () => {
      if (!frameId) frameId = requestAnimationFrame(update);
    };

    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    update();

    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);

      if (frameId) cancelAnimationFrame(frameId);
    };
  }, [initialHeight, finalHeight, scrollDistance, zoomStart, zoomEnd]);

  return (
    <section ref={wrapperRef} className="scroll-background-wrapper">
      <div ref={frameRef} className="scroll-background-frame">
        <img
          ref={imageRef}
          src={image}
          alt=""
          className="scroll-background-image"
        />

        <div className="scroll-background-overlay" />

        <div className="scroll-background-content">{children}</div>
      </div>
    </section>
  );
};

export default ScrollBackground;
