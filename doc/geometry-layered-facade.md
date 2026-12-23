# 2.5D Architectural Modelling

![Layered architectural façade](../images/geometry-layered-facade.svg)

The approach is based on **2.5D architectural modelling using layered extrusions**. It borrows from constructive solid geometry (CSG), where shapes are added and subtracted to produce more complex geometry.

Architecture lends itself particularly well to this approach because so much of a building façade consists of parallel surfaces at different depths.

## Example 1 — Modern glass façade

![Modern glass façade](../images/geometry-glass-facade.svg)

The glass is a continuous surface. The framing layer is a solid polygon with rectangular holes. The glass is visible through those holes.

There is very little modelling complexity, yet the combination of these two layers produces a recognisable architectural façade.

