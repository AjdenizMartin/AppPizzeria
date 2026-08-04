import pizzaPlaceholder from '../assets/placeholders/pizza-placeholder.webp';
import gourmetPizzaPlaceholder from '../assets/placeholders/gourmet-pizza-placeholder.webp';
import burgerPlaceholder from '../assets/placeholders/burger-placeholder.webp';
import mealDealPlaceholder from '../assets/placeholders/meal-deal-placeholder.webp';
import saucesPlaceholder from '../assets/placeholders/sauces-placeholder.webp';
import dessertPlaceholder from '../assets/placeholders/dessert-placeholder.webp';
import { buildCategoryPlaceholderImage } from './categoryPlaceholders';

export function getPlaceholderForCategory(category?: string | null): string {
  const normalized = category?.toLowerCase().trim() ?? '';

  if (normalized.includes('gourmet') && normalized.includes('pizza')) {
    return gourmetPizzaPlaceholder;
  }

  if (normalized.includes('pizza')) {
    return pizzaPlaceholder;
  }

  if (normalized.includes('burger')) {
    return burgerPlaceholder;
  }

  if (
    normalized.includes('meal') ||
    normalized.includes('deal') ||
    normalized.includes('combo') ||
    normalized.includes('family')
  ) {
    return mealDealPlaceholder;
  }

  if (normalized.includes('sauce') || normalized.includes('dip')) {
    return saucesPlaceholder;
  }

  if (
    normalized.includes('dessert') ||
    normalized.includes('cake') ||
    normalized.includes('sweet') ||
    normalized.includes('brownie')
  ) {
    return dessertPlaceholder;
  }

  return buildCategoryPlaceholderImage({
    name: category?.trim() || 'Menu Item',
    category: category ?? '',
  });
}
