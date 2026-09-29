import { asset } from 'exact';

export const EXPOSURE_SANS_FAMILIES = {
  regular: 'Exposure Sans Original 09 Regular',
  medium: 'Exposure Sans Original 09 Medium',
  semibold: 'Exposure Sans Original 09 Semibold',
  bold: 'Exposure Sans Original 09 Bold',
} as const;
export const EXCITING_LILT_FAMILY = 'Exciting Lilt';

// Keep these pointed at the working font outputs instead of copying snapshots
// into the app. A rebuild therefore always previews the newest checked-in bits.
export const exposureSansRegularAsset = asset('../../../fonts/exposure-sans/original-09/ExposureSansOriginal09-Regular.ttf');
export const exposureSansMediumAsset = asset('../../../fonts/exposure-sans/original-09/ExposureSansOriginal09-Medium.ttf');
export const exposureSansSemiboldAsset = asset('../../../fonts/exposure-sans/original-09/ExposureSansOriginal09-Semibold.ttf');
export const exposureSansBoldAsset = asset('../../../fonts/exposure-sans/original-09/ExposureSansOriginal09-Bold.ttf');
export const excitingLiltAsset = asset('../../../fonts/exciting-lilt/ExcitingLilt-Bold.ttf');
