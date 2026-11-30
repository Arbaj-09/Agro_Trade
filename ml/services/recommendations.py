from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from products.models import Product


class RecommendationService:
    """Service for content-based product recommendations using TF-IDF and Cosine Similarity"""

    def __init__(self):
        self.vectorizer = None
        self.product_matrix = None
        self.products = None

    def build_product_text(self, product):
        """Build text representation of a product for similarity calculation"""
        parts = []

        if product.name:
            parts.append(product.name)

        if product.category_fk and product.category_fk.name:
            parts.append(product.category_fk.name)

        if product.description:
            parts.append(product.description)

        if product.unit:
            parts.append(product.unit)

        return ' '.join(parts)

    def get_recommendations(self, product_id, top_n=5):
        """
        Get product recommendations using TF-IDF and cosine similarity

        Args:
            product_id: ID of the current product
            top_n: Number of recommendations to return

        Returns:
            List of recommended Product objects
        """
        try:
            # Get all active products
            all_products = Product.objects.filter(is_active=True)

            if all_products.count() < 2:
                return []

            # Get current product
            try:
                current_product = Product.objects.get(id=product_id, is_active=True)
            except Product.DoesNotExist:
                return []

            # Build text representations
            product_texts = []
            product_ids = []

            for product in all_products:
                if product.id != product_id:  # Exclude current product
                    product_texts.append(self.build_product_text(product))
                    product_ids.append(product.id)

            if not product_texts:
                return []

            # Vectorize using TF-IDF
            self.vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2)
            )

            # Fit and transform
            tfidf_matrix = self.vectorizer.fit_transform(product_texts)

            # Get the current product's text
            current_text = self.build_product_text(current_product)
            current_vector = self.vectorizer.transform([current_text])

            # Calculate cosine similarity
            similarities = cosine_similarity(current_vector, tfidf_matrix).flatten()

            # Get top N similar products
            top_indices = similarities.argsort()[-top_n:][::-1]

            # Get recommended products
            recommended_ids = [product_ids[i] for i in top_indices]
            recommended_products = Product.objects.filter(
                id__in=recommended_ids,
                is_active=True
            )

            # Sort by similarity score
            products_with_scores = []
            for product in recommended_products:
                idx = product_ids.index(product.id)
                products_with_scores.append((product, similarities[idx]))

            products_with_scores.sort(key=lambda x: x[1], reverse=True)

            return [p[0] for p in products_with_scores[:top_n]]

        except Exception as e:
            print(f"Recommendation error: {e}")
            return []
