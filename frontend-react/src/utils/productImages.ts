import pizzaPlaceholder from '../assets/placeholders/pizza-placeholder.webp';
import gourmetPizzaPlaceholder from '../assets/placeholders/gourmet-pizza-placeholder.webp';
import burgerPlaceholder from '../assets/placeholders/burger-placeholder.webp';
import mealDealPlaceholder from '../assets/placeholders/meal-deal-placeholder.webp';
import saucesPlaceholder from '../assets/placeholders/sauces-placeholder.webp';
import dessertPlaceholder from '../assets/placeholders/dessert-placeholder.webp';
import { buildCategoryPlaceholderImage } from './categoryPlaceholders';

const defaultProductImageModules = import.meta.glob<string>(
  '../assets/product-defaults/*.jpg',
  { eager: true, query: '?url', import: 'default' },
);

const defaultProductImages = Object.fromEntries(
  Object.entries(defaultProductImageModules).map(([path, imageUrl]) => {
    const filename = path.split('/').pop() ?? '';
    return [filename.replace(/\.jpg$/i, ''), imageUrl];
  }),
) as Record<string, string>;

const defaultProductImageSlugs: Record<string, string> = {
  // Pizzas
  '4 cheese': 'four-cheese',
  '4 seasons': 'four-seasons',
  calzone: 'calzone',
  'clonakilty black pudding': 'clonakilty-black-pudding',
  diavola: 'diavola',
  greca: 'greca',
  hawaiian: 'hawaiian',
  'il basilico': 'il-basilico',
  margherita: 'margherita',
  pepperoni: 'pepperoni',
  'pizza chorizo': 'pizza-chorizo',
  'pizza pollo': 'pizza-pollo',
  'prosciutto funghi': 'prosciutto-funghi',
  rustic: 'rustic',
  'spice prawn': 'spice-prawn',
  'sun dried tomato': 'sun-dried-tomato',
  'sunny side up': 'sunny-side-up',
  'tono e cipolla': 'tono-e-cipolla',
  'tutta carne': 'tutta-carne',
  vegetarian: 'vegetarian',
  'brie & pancetta': 'brie-pancetta',
  burata: 'burata',
  'egg florentine': 'egg-florentine',
  'hoisin duck': 'hoisin-duck',

  // Burgers and burger meals
  'regular burger': 'regular-burger',
  'cheese burger': 'cheese-burger',
  'double burger': 'double-burger',
  'quarter pounder': 'quarter-pounder',
  'quarter pounder w/bacon': 'quarter-pounder-bacon',
  'quarter pounder w/cheese': 'quarter-pounder-cheese',
  'half pounder': 'half-pounder',
  'chicken burger': 'chicken-burger',
  'chicken fillet burger': 'chicken-fillet-burger',
  '1/4 pounder w/cheese & bacon': 'quarter-pounder-cheese-bacon',
  'salad burger': 'salad-burger',
  'burger meal': 'burger-meal',
  'cheese burger meal': 'cheese-burger-meal',
  'double burger meal': 'double-burger-meal',
  '1/4 pounder meal': 'quarter-pounder-meal',
  '1/4 pounder cheese meal': 'quarter-pounder-cheese-meal',
  'half pounder meal': 'half-pounder-meal',
  'chicken burger meal': 'chicken-burger-meal',
  'chicken fillet burger meal': 'chicken-fillet-burger-meal',

  // Chips
  'regular chips': 'regular-chips',
  'potato wedges': 'potato-wedges',
  'small curry': 'curry-chips',
  'large curry': 'curry-chips',
  'small garlic cheese': 'garlic-cheese-chips',
  'large garlic cheese': 'garlic-cheese-chips',
  'small taco': 'taco-chips',
  'large taco': 'taco-chips',
  'fully loaded dirty chips': 'fully-loaded-dirty-chips',
  'chorizo & cheese loaded fries': 'chorizo-cheese-loaded-fries',
  'loaded taco handmade chips': 'loaded-taco-handmade-chips',
  'parmesan & garlic handmade chips': 'parmesan-garlic-handmade-chips',

  // Extras
  'chicken nuggets (6 pcs)': 'chicken-nuggets',
  'chicken tenders (4 pcs)': 'chicken-tenders',
  'chicken tenders (6 pcs)': 'chicken-tenders',
  'chicken wings (5 pcs)': 'chicken-wings',
  'garlic bread': 'garlic-bread',
  'garlic bread with cheese': 'garlic-bread-cheese',
  'garlic foccacia': 'garlic-focaccia',
  'garlic foccacia with cheese': 'garlic-focaccia-cheese',
  'nutella pizza': 'nutella-pizza',
  sausage: 'sausage',

  // Deals and sauces
  'family deal 1': 'family-deal-1',
  'family deal 2': 'family-deal-2',
  'meal deal 1': 'meal-deal-1',
  'meal deal 2': 'meal-deal-2',
  'garlic sauce': 'garlic-sauce',
  'taco sauce': 'taco-sauce',
  'curry sauce': 'curry-sauce',
  mayonnaise: 'mayonnaise',
  'chilli sauce': 'chilli-sauce',
  'bbq sauce': 'bbq-sauce',
};

const trailingPizzaSizePattern =
  /\s*(?:[-–—]\s*)?\(?\s*(?:09|9|12|16)\s*(?:["”″]|in(?:ch(?:es)?)?)?\s*\)?\s*$/i;

function normalizeProductName(name?: string | null): string {
  return (name ?? '')
    .trim()
    .replace(trailingPizzaSizePattern, '')
    .trim()
    .toLowerCase()
    .replace(/\s+/g, ' ');
}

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

export function getDefaultProductImage(
  name?: string | null,
  category?: string | null,
): string {
  const slug = defaultProductImageSlugs[normalizeProductName(name)];
  return (slug && defaultProductImages[slug]) || getPlaceholderForCategory(category);
}
