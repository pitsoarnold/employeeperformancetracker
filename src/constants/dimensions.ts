export interface DimensionDefinition {
  name: string;
  description: string;
  weight: number;
}

export const DIMENSIONS: DimensionDefinition[] = [
  { name: "Outcomes & Impact", description: "Delivers measurable results that move the team and business forward.", weight: 1 },
  { name: "Communication & Responsiveness", description: "Communicates clearly and replies to colleagues in good time.", weight: 1 },
  { name: "Collaboration & Team Engagement", description: "Works well with others and contributes to a positive team culture.", weight: 1 },
  { name: "Use of Digital Tools", description: "Uses the available systems and tools effectively in day-to-day work.", weight: 1 },
  { name: "Autonomy & Self-Management", description: "Owns their workload and priorities with limited supervision.", weight: 1 },
  { name: "Learning, Growth, Application & Feedback", description: "Seeks feedback, learns continuously and acts on development steps.", weight: 1 },
  { name: "Problem solving skills", description: "Breaks down problems and finds practical, durable solutions.", weight: 1 },
  { name: "Decision making skills", description: "Makes sound, timely decisions with the information available.", weight: 1 },
  { name: "Adaptability to change", description: "Adjusts well to shifting priorities, processes and expectations.", weight: 1 },
  { name: "Innovation & Resourcefulness", description: "Finds new and resourceful ways to deliver, with limited resources.", weight: 1 },
];

export const SCORE_LABELS: Record<number, string> = {
  1: "Very Poor",
  2: "Poor",
  3: "Average",
  4: "Good",
  5: "Excellent",
};

export function weightedAverage(scores: Record<string, number | null>): number {
  let total = 0;
  let weights = 0;
  for (const dim of DIMENSIONS) {
    const score = scores[dim.name];
    if (typeof score === "number") {
      total += score * dim.weight;
      weights += dim.weight;
    }
  }
  return weights === 0 ? 0 : total / weights;
}