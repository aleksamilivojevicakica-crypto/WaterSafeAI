# WaterSafe AI — draft pitch for HackTheCure

Target length: approximately 75–90 seconds. Record your own voice once you have tested and understood the project. The supplied captioned video is a visual demo draft.

## Narration

**Problem**

Changes in river conditions can affect water treatment and ecosystem monitoring. A monitoring station tells us what was measured, but understanding what might happen tomorrow is also useful. WaterSafe AI is an environmental monitoring prototype that estimates next-day river turbidity.

**Demonstration**

The overview uses actual historical observations from three United States Geological Survey stations. Here we can select a station, view its measurements, and see an estimated next-day mean turbidity with an empirical uncertainty interval. The station map makes these locations easy to explore.

In the simulation lab, I can change flow, turbidity, temperature, conductivity or dissolved oxygen and see the trained model respond instantly. I can also switch between four trained algorithms. The model runs locally in the browser, so it requires no API key.

**Evidence**

We trained on data from 2020 through 2023, selected a model using 2024, and held out 2025 for testing. Linear regression had the lowest validation mean absolute error. On the test period, its error was 3.68 FNU compared with 4.52 for the persistence baseline, about 18.6 percent lower.

**Impact and limitations**

The goal is to make historical environmental data and predictive modeling accessible to students and monitoring teams. It estimates cloudiness, not whether water is safe to drink. It uses archived measurements and needs broader validation for real-world deployment. Thank you.

## Submission notes

- Track: Environmental Development.
- Demonstrate a working application, not only slides.
- Include the repository and a live or downloadable demo link.
- Mention how the data is sourced, why the split is chronological, how the baseline works and where the model fails.
- Clearly disclose AI-assisted development according to the organizer's rules. Review and test the code yourself and adapt the pitch in your own words.
