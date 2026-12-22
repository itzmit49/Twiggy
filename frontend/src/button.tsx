import React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
import { twMerge } from "tailwind-merge";
const styles = cva(
  "inline-flex items-center justify-center focus-visible:ring-2 disabled:pointer-events-none",
  {
    variants: {
      variant: { default: "primary", outline: "border bg-transparent" },
    },
    defaultVariants: { variant: "default" },
  },
);
export const Button = React.forwardRef<
  HTMLButtonElement,
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    asChild?: boolean;
    variant?: "default" | "outline";
  }
>(({ asChild = false, className, variant, ...props }, ref) => {
  const Component = asChild ? Slot : "button";
  return (
    <Component
      ref={ref}
      className={twMerge(styles({ variant }), className)}
      {...props}
    />
  );
});
Button.displayName = "Button";
