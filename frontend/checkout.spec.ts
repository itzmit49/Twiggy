import {test,expect} from '@playwright/test'
test('guest live checkout',async({page})=>{
 test.setTimeout(90000)
 await page.goto('http://localhost:5173')
 await page.getByText('Explore as guest').click()
 await page.getByText('Add · ₹120').click()
 await expect(page.getByText('Total ₹140',{exact:true})).toBeVisible()
 await page.getByRole('button',{name:'Review order'}).click()
 await expect(page.getByText('Confirm order',{exact:true})).toBeVisible()
 await page.screenshot({path:'../docs/review.png'})
 await page.getByText('Confirm order',{exact:true}).click()
 await expect(page.getByRole('heading',{name:/PLACED/})).toBeVisible()
 await expect(page.getByText('Total ₹0',{exact:true})).toBeVisible()
})
