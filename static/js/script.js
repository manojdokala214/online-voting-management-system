/**
 * Online Voting Management System - Main Script
 * Handles form validation, UI interactions, and Bootstrap enhancements.
 */

$(document).ready(function() {
    
    // 1. Smooth Scrolling for anchor links
    $('a[href^="#"]').on('click', function(event) {
        var target = $(this.getAttribute('href'));
        if (target.length) {
            event.preventDefault();
            $('html, body').stop().animate({
                scrollTop: target.offset().top - 80 // Adjust for sticky navbar
            }, 800, 'swing');
        }
    });

    // 2. Animate elements on scroll (Simple fade in up based on class)
    // Could use IntersectionObserver for better performance but jQuery is requested.
    var $window = $(window);
    function checkVisibility() {
        var windowHeight = $window.height();
        var windowTopPosition = $window.scrollTop();
        var windowBottomPosition = (windowTopPosition + windowHeight);

        $('.feature-card, .candidate-card').each(function() {
            var $element = $(this);
            var elementHeight = $element.outerHeight();
            var elementTopPosition = $element.offset().top;
            var elementBottomPosition = (elementTopPosition + elementHeight);

            // Check to see if this current container is within viewport
            if ((elementBottomPosition >= windowTopPosition) &&
                (elementTopPosition <= windowBottomPosition)) {
                $element.addClass('in-view');
            }
        });
    }

    $window.on('scroll resize', checkVisibility);
    $window.trigger('scroll');

    // 3. Counter Animation for Statistics
    $('.counter').each(function () {
        var $this = $(this);
        // We only animate numbers. If it's a string like '24/7' we might skip or handle specially.
        var text = $this.text();
        if(text === '24/7' || text === '100%') {
            return; // Skip complex texts
        }
        
        var countTo = parseInt(text, 10);
        if(!isNaN(countTo)) {
            $({ countNum: 0 }).animate({
                countNum: countTo
            },
            {
                duration: 2000,
                easing: 'swing',
                step: function() {
                    $this.text(Math.floor(this.countNum));
                },
                complete: function() {
                    $this.text(this.countNum);
                    // Add percent back if it was there
                    if(text.indexOf('%') !== -1) {
                         $this.text(this.countNum + '%');
                    }
                }
            });
        }
    });

    // 4. Form Validation Logic
    const votingForm = document.getElementById('votingForm');
    
    if (votingForm) {
        // Handle form submission via jQuery
        $(votingForm).on('submit', function(event) {
            
            // Prevent default HTML5 validation
            event.preventDefault();
            event.stopPropagation();
            
            let isValid = true;
            
            // Validate Name
            const $name = $('#name');
            if ($name.val().trim().length < 3) {
                $name.addClass('is-invalid');
                isValid = false;
            } else {
                $name.removeClass('is-invalid').addClass('is-valid');
            }
            
            // Validate DOB
            const $dob = $('#dob');
            if ($dob.val()) {
                const dobDate = new Date($dob.val());
                const today = new Date();
                let age = today.getFullYear() - dobDate.getFullYear();
                const m = today.getMonth() - dobDate.getMonth();
                if (m < 0 || (m === 0 && today.getDate() < dobDate.getDate())) {
                    age--;
                }
                
                if (age < 18) {
                    $dob.addClass('is-invalid').removeClass('is-valid');
                    isValid = false;
                } else {
                    $dob.removeClass('is-invalid').addClass('is-valid');
                }
            } else {
                $dob.addClass('is-invalid').removeClass('is-valid');
                isValid = false;
            }
            
            // Validate Email Using Regex
            const $email = $('#email');
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test($email.val().trim())) {
                $email.addClass('is-invalid');
                isValid = false;
            } else {
                $email.removeClass('is-invalid').addClass('is-valid');
            }
            
            // Validate Candidate Selection
            const $candidate = $('#candidate');
            if (!$candidate.val()) {
                $candidate.addClass('is-invalid');
                isValid = false;
            } else {
                $candidate.removeClass('is-invalid').addClass('is-valid');
            }
            
            // Validate Confirmation Checkbox
            const $confirmation = $('#confirmation');
            if (!$confirmation.is(':checked')) {
                $confirmation.addClass('is-invalid');
                isValid = false;
            } else {
                $confirmation.removeClass('is-invalid').addClass('is-valid');
            }
            
            // If valid, show the confirmation modal instead of submitting immediately
            if (isValid) {
                // Get selected candidate text snippet (just the name)
                const selectedText = $("#candidate option:selected").text().split('-')[0].trim();
                $('#modalCandidateName').text(selectedText);
                
                // Show modal
                var confirmModal = new bootstrap.Modal(document.getElementById('confirmVoteModal'));
                confirmModal.show();
                
                // Handle the actual submit button inside the modal
                $('#confirmSubmitBtn').off('click').on('click', function() {
                    // Change button state
                    $(this).html('<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Submitting...').prop('disabled', true);
                    
                    // Actually submit the form
                    votingForm.submit();
                });
            }
            
            // Add classes back to parent form for Bootstrap styling if needed natively
            $(votingForm).addClass('was-validated');
        });
        
        // Remove validation classes on input change for better UX
        $('input, select').on('input change', function() {
            $(this).removeClass('is-invalid is-valid');
            $(votingForm).removeClass('was-validated');
        });
    }

    // 5. Results Progress Bars Animation
    // We animate the width from 0 to target percentage when the page loads
    setTimeout(function() {
        $('.progress-bar').each(function() {
            var targetWidth = $(this).attr('data-width');
            $(this).css('width', targetWidth);
        });
    }, 500);

    // 6. Dismiss flask flash messages automatically after 5 seconds
    setTimeout(function() {
        $('.alert').alert('close');
    }, 5000);
});
