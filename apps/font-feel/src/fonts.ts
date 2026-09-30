import { asset } from 'exact';

export const EXPOSURE_SANS_FAMILIES = {
  regular: 'Exposure Sans Original 10 Regular',
  medium: 'Exposure Sans Original 10 Medium',
  semibold: 'Exposure Sans Original 10 Semibold',
  bold: 'Exposure Sans Original 10 Bold',
} as const;
export const EXCITING_LILT_FAMILY = 'Exciting Lilt';
export const EXCITING_LILT_SEMIBOLD_FAMILY = 'Exciting Lilt Semibold';

// Keep these pointed at the working font outputs instead of copying snapshots
// into the app. A rebuild therefore always previews the newest checked-in bits.
export const exposureSansRegularAsset = asset('../../../fonts/exposure-sans/original-10/ExposureSansOriginal10-Regular.ttf');
export const exposureSansMediumAsset = asset('../../../fonts/exposure-sans/original-10/ExposureSansOriginal10-Medium.ttf');
export const exposureSansSemiboldAsset = asset('../../../fonts/exposure-sans/original-10/ExposureSansOriginal10-Semibold.ttf');
export const exposureSansBoldAsset = asset('../../../fonts/exposure-sans/original-10/ExposureSansOriginal10-Bold.ttf');
export const excitingLiltAsset = asset('../../../fonts/exciting-lilt/ExcitingLilt-Bold.ttf');
export const excitingLiltSemiboldAsset = asset('../../../fonts/exciting-lilt/ExcitingLilt-Semibold.ttf');
