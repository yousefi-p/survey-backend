// Survey Admin JavaScript Enhancements

(function($) {
    'use strict';

    $(document).ready(function() {
        
        // Add Persian number conversion
        function toPersianNumbers(str) {
            const persianDigits = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
            return str.replace(/[0-9]/g, function(digit) {
                return persianDigits[parseInt(digit)];
            });
        }

        // Convert numbers in survey statistics
        $('.survey-stats .form-row input[readonly]').each(function() {
            const value = $(this).val();
            if (/^\d+$/.test(value)) {
                $(this).val(toPersianNumbers(value));
                $(this).addClass('persian-numbers');
            }
        });

        // Enhance question type selection
        $('select[name$="question_type"]').change(function() {
            const selectedType = $(this).val();
            const $row = $(this).closest('.inline-related');
            
            // Remove existing type classes
            $row.removeClass('type-text type-single-choice type-multiple-choice type-score');
            
            // Add class based on selection
            if (selectedType) {
                $row.addClass('type-' + selectedType.replace('_', '-'));
            }
        }).trigger('change');

        // Auto-expand first section and question
        $('.inline-group:first-child .collapse').removeClass('collapse');
        $('.inline-related:first-child .collapse').removeClass('collapse');

        // Add question counter
        function updateQuestionNumbers() {
            $('.inline-related h3').each(function(index) {
                const $title = $(this);
                const questionNum = toPersianNumbers((index + 1).toString());
                if (!$title.find('.question-number').length) {
                    $title.prepend('<span class="question-number">سوال ' + questionNum + ': </span>');
                }
            });
        }

        // Update question numbers initially and when questions are added/removed
        updateQuestionNumbers();
        $(document).on('formset:added', updateQuestionNumbers);
        $(document).on('formset:removed', updateQuestionNumbers);

        // Add section counter
        function updateSectionNumbers() {
            $('.inline-group h2').each(function(index) {
                const $title = $(this);
                const sectionNum = toPersianNumbers((index + 1).toString());
                if (!$title.find('.section-number').length) {
                    $title.prepend('<span class="section-number">بخش ' + sectionNum + ': </span>');
                }
            });
        }

        updateSectionNumbers();
        $(document).on('formset:added', updateSectionNumbers);

        // Improve add buttons
        $('.add-row a').each(function() {
            const $link = $(this);
            const text = $link.text();
            if (text.includes('question')) {
                $link.html('+ افزودن سوال جدید');
            } else if (text.includes('section')) {
                $link.html('+ افزودن بخش جدید');
            }
        });

        // Add confirmation for delete actions
        $(document).on('click', '.delete', function(e) {
            if (!confirm('آیا مطمئن هستید که می‌خواهید این مورد را حذف کنید؟')) {
                e.preventDefault();
            }
        });

        // Auto-save functionality (optional)
        let autoSaveTimeout;
        $('input, textarea, select').on('change keyup', function() {
            clearTimeout(autoSaveTimeout);
            autoSaveTimeout = setTimeout(function() {
                // Show auto-save indicator
                if (!$('.auto-save-indicator').length) {
                    $('<div class="auto-save-indicator">در حال ذخیره خودکار...</div>')
                        .appendTo('body')
                        .fadeIn()
                        .delay(2000)
                        .fadeOut(function() {
                            $(this).remove();
                        });
                }
            }, 3000);
        });

        // Enhance textarea auto-resize
        $('textarea').each(function() {
            this.setAttribute('style', 'height:' + (this.scrollHeight) + 'px;overflow-y:hidden;');
        }).on('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });

        // Add character counter for text fields
        $('textarea, input[type="text"]').each(function() {
            const maxLength = $(this).attr('maxlength');
            if (maxLength) {
                const $counter = $('<div class="char-counter"></div>');
                $(this).after($counter);
                
                $(this).on('input', function() {
                    const currentLength = $(this).val().length;
                    const remaining = maxLength - currentLength;
                    $counter.text(toPersianNumbers(currentLength.toString()) + ' / ' + toPersianNumbers(maxLength));
                    
                    if (remaining < 10) {
                        $counter.css('color', '#dc3545');
                    } else {
                        $counter.css('color', '#6c757d');
                    }
                }).trigger('input');
            }
        });

        // Keyboard shortcuts
        $(document).keydown(function(e) {
            // Ctrl+S to save
            if (e.ctrlKey && e.key === 's') {
                e.preventDefault();
                $('input[name="_save"]').click();
            }
            
            // Ctrl+Shift+S to save and continue editing
            if (e.ctrlKey && e.shiftKey && e.key === 'S') {
                e.preventDefault();
                $('input[name="_continue"]').click();
            }
        });

        // Show/hide sections based on content
        $('.inline-group').each(function() {
            const $group = $(this);
            const hasContent = $group.find('input, textarea, select').filter(function() {
                return $(this).val() && $(this).val().trim() !== '';
            }).length > 0;
            
            if (!hasContent && $group.find('.empty-form').length > 0) {
                $group.addClass('collapsed');
            }
        });

        // Add progress indicator
        function updateProgress() {
            const totalFields = $('input:visible, textarea:visible, select:visible').not('[type="hidden"]').length;
            const filledFields = $('input:visible, textarea:visible, select:visible').not('[type="hidden"]').filter(function() {
                return $(this).val() && $(this).val().trim() !== '';
            }).length;
            
            const progress = Math.round((filledFields / totalFields) * 100);
            
            if (!$('.progress-indicator').length) {
                $('<div class="progress-indicator">پیشرفت تکمیل: <span class="progress-text"></span></div>')
                    .prependTo('.submit-row');
            }
            
            $('.progress-text').text(toPersianNumbers(progress.toString()) + '%');
        }

        // Update progress on field changes
        $('input, textarea, select').on('change keyup', updateProgress);
        updateProgress();
    });

})(django.jQuery);