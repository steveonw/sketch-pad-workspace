# Riemann Sums the Long Way: narration (word for word, from v2)

Taken from the caption track of `Riemann_Sums_the_Long_Way_v2.mp4` (7:40), split at its chapters. Use these sentences exactly, one per line, in this order. The answer to the quiz in scene 10 is in scene 11, on a new board.

## Scene 1: Area under a curve

Let's start with a problem that sounds simple.
How much area sits under the curve y equals x squared, from x equals zero to x equals two?
The trouble is the top edge, which curves.
There's no simple area formula for a shape like that.
But we do know the area of a rectangle: width times height.
So we cover the region with thin rectangles, and add up their areas.
That sum of rectangle areas is called a Riemann sum.
In this video, we'll compute one completely by hand, step by step.

## Scene 2: The five-step recipe

Every Riemann sum follows the same five steps.
Step one: find the width of each rectangle, called delta x, which is b minus a, divided by n.
Here, a and b are the ends of the interval, and n is the number of rectangles.
Step two: list the x values where you'll measure each height.
Step three: plug each of those x values into the function to get the heights.
Step four: multiply each height by delta x, to get each rectangle's area.
Step five: add all those areas together.
In symbols: add up f of x sub i, times delta x, over every rectangle.
Left, right, and midpoint sums differ only in step two: which x values you use.

## Scene 3: Step one: the width

Let's use four rectangles, so a is zero, b is two, and n is four.
Delta x is two minus zero, divided by four, which is one half.
Start at zero and keep adding one half.
That gives the points zero, one half, one, one and a half, and two.
These points cut the interval into four strips, each one half wide.
Watch out: there are five points, but only four rectangles.
Next, we decide which point in each strip sets the height.

## Scene 4: The left sum

For a left sum, each rectangle's height comes from the left edge of its strip.
So we use the first four points: zero, one half, one, and one and a half.
Square each one, to get zero, one quarter, one, and two and a quarter.
The left sum, L four, is delta x times the sum of those four heights.
That's one half, times zero plus one quarter plus one plus two and a quarter.
The heights add up to three and a half, and half of that is one point seven five.
Because x squared is increasing here, every left rectangle sits below the curve.
So the left sum is an underestimate.

## Scene 5: The right sum

For a right sum, the height comes from the right edge of each strip instead.
Now the x values are one half, one, one and a half, and two.
Their squares are one quarter, one, two and a quarter, and four.
R four is delta x times the sum of those heights.
The heights add up to seven and a half.
Half of seven and a half gives R four equals three point seven five.
This time every rectangle pokes above the curve, so the right sum overestimates.

## Scene 6: The midpoint sum

For a midpoint sum, measure the height at the center of each strip.
The midpoints are one quarter, three quarters, five quarters, and seven quarters.
Squaring them gives one sixteenth, nine sixteenths, twenty five sixteenths, and forty nine sixteenths.
Multiply their sum by one half.
The sixteenths add up to eighty four sixteenths, which is five and a quarter.
Half of five and a quarter is two point six two five.
Each rectangle is a little too high on one side, and too low on the other, so the errors partly cancel.

## Scene 7: Comparing the answers

Let's line up our three answers.
The left sum gave one point seven five, and the right sum gave three point seven five.
The midpoint sum gave two point six two five.
The true area turns out to be eight thirds, about two point six six seven.
So the midpoint sum was by far the closest.
Using more rectangles helps every method.
With eight right rectangles we get about three point one nine, with sixteen, about two point nine two, and with a hundred, about two point seven one.
As n grows, the sum closes in on the exact area.

## Scene 8: All the way: n rectangles

To get the exact area, we do the same five steps with n rectangles, where n can be any number.
The width of each rectangle is now two divided by n.
Right endpoint number i is i times delta x, which is two i over n.
Its height is that squared: four i squared, over n squared.
Multiply by the width, two divided by n, and add from i equals one up to n.
Pull the constants out front, and we're left with eight over n cubed, times the sum of i squared.

## Scene 9: Taking the limit

There's a known formula for the sum of the first n squares: n, times n plus one, times two n plus one, all over six.
Substitute it in, cancel one n, and the right sum becomes four times n plus one, times two n plus one, over three n squared.
Let's check it with n equals four.
We get one hundred eighty over forty eight, which is three point seven five, matching our right sum.
Now let n go to infinity.
Multiplied out, the top is eight n squared plus twelve n plus four, and the bottom is three n squared.
For huge n, only the n squared terms matter, so the limit is eight thirds.
That limit is exactly what the definite integral of x squared from zero to two means.
So the area is eight thirds, about two point six six seven.

## Scene 10: Recap and your turn

Quick recap.
Find delta x, choose your n sample points, find the heights, multiply by delta x, and add.
Two classic mistakes: using n plus one points instead of n, and forgetting to multiply by delta x.
Now it's your turn.
Find the left Riemann sum for f of x equals x plus one, on the interval from zero to four, with four rectangles.
Pause the video and work it out the long way.
What do you get?

## Scene 11: Answer

Here's the answer.
Delta x is four minus zero, divided by four, which is one.
The left endpoints are zero, one, two, and three.
Plugging in gives heights of one, two, three, and four.
Multiply each by one and add them up: the left sum is ten.
The true area is a trapezoid with area twelve.
The function is increasing, so once again the left sum came in low.
And that's a Riemann sum, done the long way.
