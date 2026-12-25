import { t } from "./text";

type Limits = { side: number; bytes: number };
/** Big enough for small handwriting. */
export const PAGE: Limits = { side: 1800, bytes: 4_000_000 };
/** Big enough to look good on the wall. */
export const WALL: Limits = { side: 1000, bytes: 600_000 };

/** A smaller JPEG copy. Drawing it again also leaves out where and when the photo was taken. */
export async function shrink(file: File, { side, bytes }: Limits): Promise<Blob> {
  let picture: ImageBitmap;
  try {
    picture = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw new Error(t("That file isn’t a picture this browser can open. Try a JPEG or PNG."));
  }
  const scale = Math.min(1, side / Math.max(picture.width, picture.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(picture.width * scale);
  canvas.height = Math.round(picture.height * scale);
  const pen = canvas.getContext("2d")!;
  pen.fillStyle = "#fff";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.drawImage(picture, 0, 0, canvas.width, canvas.height);
  picture.close();
  for (const quality of [0.86, 0.7, 0.5]) {
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", quality));
    if (blob && blob.size <= bytes) return blob;
  }
  throw new Error(t("That picture couldn’t be made small enough. Try another one."));
}
