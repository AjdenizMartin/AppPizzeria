import { useState } from 'react';
import type { SyntheticEvent } from 'react';
import { buildApiUrl } from '../services/api';
import { getDefaultProductImage } from '../utils/productImages';

type ProductImageProps = {
  src?: string | null;
  alt: string;
  name?: string | null;
  category?: string | null;
  className?: string;
  loading?: 'eager' | 'lazy';
  onImageError?: (event: SyntheticEvent<HTMLImageElement>) => void;
};

export function ProductImage({
  src,
  alt,
  name,
  category,
  className,
  loading = 'lazy',
  onImageError,
}: ProductImageProps) {
  const fallbackSrc = getDefaultProductImage(name ?? alt, category);
  const productSrc = src ? buildApiUrl(src) : null;
  const [failedProductSrc, setFailedProductSrc] = useState<string | null>(null);
  const imageSrc =
    productSrc && failedProductSrc !== productSrc ? productSrc : fallbackSrc;

  const handleError = (event: SyntheticEvent<HTMLImageElement>) => {
    if (imageSrc === fallbackSrc) return;

    setFailedProductSrc(productSrc);
    onImageError?.(event);
  };

  return (
    <img
      src={imageSrc}
      alt={alt}
      className={className}
      loading={loading}
      onError={handleError}
    />
  );
}
