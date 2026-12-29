function qtySum() {
    var adults   = parseInt(document.querySelector("input[name='adult']")?.value)   || 0;
    var children = parseInt(document.querySelector("input[name='children']")?.value) || 0;
    var tot = adults + children;
    var cardQty = document.querySelector(".qtyTotal");
    if (cardQty) cardQty.innerHTML = tot;
}
qtySum();
$(function() {
    $(".qtyButtons input").after('<div class="qtyInc"></div>');
    $(".qtyButtons input").before('<div class="qtyDec"></div>');
    $(".qtyDec, .qtyInc").on("click", function() {
        var $button = $(this);
        var oldValue = $button.parent().find("input").val();
        if ($button.hasClass('qtyInc')) {
            var newVal = parseFloat(oldValue) + 1;
        } else {
            if (oldValue > 0) {
                var newVal = parseFloat(oldValue) - 1;
            } else {
                newVal = 0;
            }
        }
        $button.parent().find("input").val(newVal);
        qtySum();
        $(".qtyTotal").addClass("rotate-x");
    });

    function removeAnimation() {
        $(".qtyTotal").removeClass("rotate-x");
    }
    const counter = document.querySelector(".qtyTotal");
    counter.addEventListener("animationend", removeAnimation);
});
$(window).on('load resize', function() {
    var panelTrigger = $('.booking-widget .panel-dropdown a');
    $('.booking-widget .panel-dropdown .panel-dropdown-content').css({
        'width': panelTrigger.outerWidth()
    });
});