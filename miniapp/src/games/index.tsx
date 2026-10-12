import { ComponentType } from "react";
import { GameProps } from "./engine";
import { Schulte } from "./Schulte";
import { DoubleSchulte } from "./DoubleSchulte";
import { Reaction } from "./Reaction";
import { Proofreading } from "./Proofreading";
import { Neurobic } from "./Neurobic";

export const GAME_RENDERERS: Record<string, ComponentType<GameProps>> = {
  schulte: Schulte,
  schulte_double: DoubleSchulte,
  reaction: Reaction,
  proofreading: Proofreading,
  neurobic: Neurobic,
};

export const GAME_ICONS: Record<string, string> = {
  schulte: "🔢", schulte_double: "🔴", reaction: "⚡", proofreading: "🔤", neurobic: "🧩",
};
