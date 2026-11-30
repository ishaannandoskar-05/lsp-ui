
import React, { useEffect, useRef } from "react";
import "./ScrollBackground.css";

const ScrollBackground = ({
  image = "../../public/logo.png",
  initialHeight = 100,
  finalHeight = 45,
  scrollDistance = 900,
  minHeight = 40,
  children,
}) => {
  const imageRef = useRef(null);
  const progressRef = useRef(0);
  const targetRef = useRef(0);
  const frameRef = useRef(null);

  useEffect(() => {
    const updateScroll = () => {
      targetRef.current = Math.min(
        window.scrollY / scrollDistance,
        1
      );

      if (!frameRef.current) {
        frameRef.current = requestAnimationFrame(animate);
      }
    };

    const animate = () => {
      // Smooth easing
      progressRef.current +=
        (targetRef.current - progressRef.current) * 0.075;

      const progress = progressRef.current;

      const height =
        initialHeight -
        (initialHeight - finalHeight) * progress;

      const imageHeight =
        160 - 60 * progress;

      if (imageRef.current) {
        imageRef.current.style.height =
          `${Math.max(height, minHeight)}vh`;

        imageRef.current.style.backgroundSize =
          `auto ${imageHeight}%`;
      }

      if (
        Math.abs(targetRef.current - progressRef.current) >
        0.001
      ) {
        frameRef.current = requestAnimationFrame(animate);
      } else {
        frameRef.current = null;
      }
    };

    window.addEventListener("scroll", updateScroll, {
      passive: true,
    });

    updateScroll();

    return () => {
      window.removeEventListener("scroll", updateScroll);

      if (frameRef.current) {
        cancelAnimationFrame(frameRef.current);
      }
    };
  }, [initialHeight, finalHeight, scrollDistance, minHeight]);

  return (
    <div className="scroll-background-wrapper">
      <div
        ref={imageRef}
        className="scroll-background-image"
        style={{
          backgroundImage: `url(${image})`,
          height: `${initialHeight}vh`,
        }}
      />

      <div className="scroll-background-content">
        {children}
      </div>
    </div>
  );
};

export default ScrollBackground;
