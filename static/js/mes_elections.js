// Animation au chargement de la page
document.addEventListener('DOMContentLoaded', function() {
    // Ajouter la classe animated-background au body
    const animatedBackground = document.createElement('div');
    animatedBackground.className = 'animated-background';
    animatedBackground.innerHTML = `
        <div class="floating-shapes">
            <div class="shape shape-1"></div>
            <div class="shape shape-2"></div>
            <div class="shape shape-3"></div>
            <div class="shape shape-4"></div>
            <div class="shape shape-5"></div>
        </div>
    `;
    document.body.insertBefore(animatedBackground, document.body.firstChild);

    // Animation des cartes au scroll
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.animationPlayState = 'running';
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);

    // Observer les cartes d'élection
    document.querySelectorAll('.card').forEach(card => {
        card.classList.add('election-card-animated');
        observer.observe(card);
    });

    // Effet de survol amélioré pour les boutons
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(button => {
        button.addEventListener('mouseenter', function() {
            if (!this.disabled && !this.classList.contains('btn-secondary')) {
                this.style.transform = 'translateY(-2px)';
            }
        });
        
        button.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });

    // Animation de chargement pour les boutons de vote
    const voteButtons = document.querySelectorAll('.btn-success');
    voteButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            const originalText = this.innerHTML;
            this.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Chargement...';
            this.disabled = true;
            
            // Simuler un chargement (à remplacer par votre logique réelle)
            setTimeout(() => {
                this.innerHTML = originalText;
                this.disabled = false;
            }, 2000);
        });
    });
});