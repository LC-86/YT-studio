// 纸张平铺：画布比纸张贴图大时，按贴图原始像素重复铺开，不拉伸（layout.json 的 canvas.paper.tile）。

export type Tile = {width: number; height: number};

/** 从 (0,0) 起按 tile 大小排满画布的各块左上角；最后一行一列可以超出画布（由画布裁掉） */
export const paperTiles = (canvasWidth: number, canvasHeight: number, tile: Tile): Array<{x: number; y: number}> => {
  const cols = Math.ceil(canvasWidth / tile.width);
  const rows = Math.ceil(canvasHeight / tile.height);
  const out: Array<{x: number; y: number}> = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) out.push({x: c * tile.width, y: r * tile.height});
  return out;
};
