// responsive.js
class ResponsiveManager {
    constructor() {
        this.mobileMenuBtn = document.getElementById('mobileMenuBtn');
        this.navLinks = document.querySelector('.nav-links');
        this.init();
    }

    init() {
        this.setupMobileMenu();
        this.setupResponsiveFeatures();
        this.setupVoteHandlers();
        this.setupScrollAnimations();
        this.createParticles();
        this.startCountdown();
    }

    setupMobileMenu() {
        if (this.mobileMenuBtn) {
            this.mobileMenuBtn.addEventListener('click', () => {
                this.navLinks.classList.toggle('active');
                const icon = this.mobileMenuBtn.querySelector('i');
                if (this.navLinks.classList.contains('active')) {
                    icon.classList.remove('fa-bars');
                    icon.classList.add('fa-times');
                } else {
                    icon.classList.remove('fa-times');
                    icon.classList.add('fa-bars');
                }
            });

            // Fermer le menu en cliquant à l'extérieur
            document.addEventListener('click', (e) => {
                if (!this.navLinks.contains(e.target) && !this.mobileMenuBtn.contains(e.target)) {
                    this.navLinks.classList.remove('active');
                    const icon = this.mobileMenuBtn.querySelector('i');
                    icon.classList.remove('fa-times');
                    icon.classList.add('fa-bars');
                }
            });
        }
    }

    setupVoteHandlers() {
        // Gestionnaire pour les formulaires de vote
        document.querySelectorAll('.vote-form').forEach(form => {
            form.addEventListener('submit', (e) => {
                // Afficher le loading avant la soumission
                this.showLoading();
                
                // La soumission se fait normalement
                // Le formulaire redirigera vers la vue 'voter' qui créera le vote
                // Puis votre vue 'voter' devra rediriger vers 'confirmation_vote'
            });
        });

        // Gestionnaire pour les cartes de candidats (clic sur toute la carte)
        document.querySelectorAll('.candidate-card').forEach(card => {
            card.addEventListener('click', (e) => {
                // Ne pas déclencher si on clique sur le bouton "Voter" (déjà géré)
                if (!e.target.closest('.btn-vote')) {
                    const voteForm = card.querySelector('.vote-form');
                    if (voteForm) {
                        this.showLoading();
                        // Soumettre le formulaire
                        voteForm.submit();
                    }
                }
            });
        });
    }

    setupResponsiveFeatures() {
        // Ajuster la grille des candidats en fonction de la taille d'écran
        this.adjustGridLayout();
        window.addEventListener('resize', () => this.adjustGridLayout());

        // Optimiser les animations pour mobile
        this.optimizeAnimations();
    }

    adjustGridLayout() {
        const screenWidth = window.innerWidth;
        const candidatesGrid = document.querySelector('.candidates-grid');
        const detailsGrid = document.querySelector('.details-grid');

        if (screenWidth <= 480) {
            if (candidatesGrid) {
                candidatesGrid.style.gridTemplateColumns = '1fr';
            }
            if (detailsGrid) {
                detailsGrid.style.gridTemplateColumns = '1fr';
            }
        } else if (screenWidth <= 768) {
            if (candidatesGrid) {
                candidatesGrid.style.gridTemplateColumns = 'repeat(auto-fit, minmax(250px, 1fr))';
            }
            if (detailsGrid) {
                detailsGrid.style.gridTemplateColumns = 'repeat(auto-fit, minmax(200px, 1fr))';
            }
        }
    }

    optimizeAnimations() {
        if (window.innerWidth <= 768) {
            document.documentElement.style.setProperty('--animation-duration', '0.5s');
        } else {
            document.documentElement.style.setProperty('--animation-duration', '0.8s');
        }
    }

    setupScrollAnimations() {
        const observerOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        };

        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }
            });
        }, observerOptions);

        document.querySelectorAll('.fade-in-up').forEach(el => {
            observer.observe(el);
        });
    }

    createParticles() {
        const container = document.querySelector('.particles-container');
        if (!container) return;

        container.innerHTML = '';

        const particleCount = window.innerWidth <= 768 ? 4 : 8;
        
        for (let i = 0; i < particleCount; i++) {
            const particle = document.createElement('div');
            particle.className = 'particle';
            particle.style.left = Math.random() * 100 + 'vw';
            particle.style.animationDelay = Math.random() * 8 + 's';
            particle.style.animationDuration = (Math.random() * 6 + 10) + 's';
            container.appendChild(particle);
        }
    }

    startCountdown() {
        this.updateCountdown();
        setInterval(() => this.updateCountdown(), 60000);
    }

    updateCountdown() {
        const countdownElements = document.querySelectorAll('.countdown');
        countdownElements.forEach(element => {
            const endDate = new Date(element.getAttribute('data-end'));
            const now = new Date();
            const diff = endDate - now;

            if (diff <= 0) {
                element.innerHTML = '<span style="color: var(--danger);">Élection terminée</span>';
                return;
            }

            const days = Math.floor(diff / (1000 * 60 * 60 * 24));
            const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
            const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));

            let text = '';
            if (days > 0) text += `<span style="color: var(--accent-gold);">${days}j</span> `;
            if (hours > 0) text += `<span style="color: var(--secondary-blue);">${hours}h</span> `;
            text += `<span style="color: var(--success);">${minutes}m</span>`;

            element.innerHTML = text;
        });
    }

    showLoading() {
        const loadingOverlay = document.getElementById('loadingOverlay');
        if (loadingOverlay) {
            loadingOverlay.style.display = 'flex';
        }
    }

    hideLoading() {
        const loadingOverlay = document.getElementById('loadingOverlay');
        if (loadingOverlay) {
            loadingOverlay.style.display = 'none';
        }
    }
}

// Initialisation
document.addEventListener('DOMContentLoaded', function() {
    const responsiveManager = new ResponsiveManager();

    // Effets de survol
    document.querySelectorAll('.candidate-card').forEach(card => {
        card.addEventListener('mouseenter', function() {
            if (window.innerWidth > 768) {
                this.style.transform = 'translateY(-8px) scale(1.02)';
            }
        });
        
        card.addEventListener('mouseleave', function() {
            if (window.innerWidth > 768) {
                this.style.transform = 'translateY(-2px) scale(1)';
            } else {
                this.style.transform = 'none';
            }
        });

        card.addEventListener('touchstart', function() {
            this.style.transform = 'scale(0.98)';
        });

        card.addEventListener('touchend', function() {
            this.style.transform = 'scale(1)';
        });
    });

    window.addEventListener('resize', () => {
        responsiveManager.createParticles();
    });
});