# SVG-only pixel assets — revision 2

34 individual SVG assets, plus preview.svg. Open preview.svg to inspect forest and grass repeated 3 × 3. No embedded bitmaps, dependencies, fonts, or scripts.

Updated forest-canopy.svg: fuller overlapping crowns, brighter greens, small brand-neon highlights. Tile: 64 × 64, repeats on both axes.
Updated tree-crown.svg: transparent individual crown, now 40 × 40 (previously 32 × 32). Use the updated anchor [20,20].
Added grass-textured.svg: 64 × 64, repeats on both axes.
Added grass-tuft.svg: transparent 16 × 16 decorative object.
Original grass-checker.svg retained: exactly two colors, 64 × 64, repeats on both axes.

Original brand colors remain exact. Four additional foliage shades are listed in manifest.json; these supplement the previous two dark grass shades. The remaining assets are unchanged.

All coordinates are integer pixels. Use integer scaling and nearest-neighbor filtering for raster display. SVG files use shape-rendering="crispEdges". The manifest lists sizes and repeat directions. Concrete placement remains restricted to building surroundings by your application's placement rules.

## Revision 3: brighter neon grass

Grass texture, checkerboard, tuft and meadow now use brighter greens (#357a20, #49a82a, #75d936). Textured grass and tufts include exact brand Accent #39ff14. Checkerboard still uses exactly two colors. Geometry, sizes, transparency and repeat periods are unchanged.
