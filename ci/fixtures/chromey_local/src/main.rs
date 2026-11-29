use chromey::{Browser, BrowserConfig};
use futures_util::StreamExt;
use std::{env, error::Error, time::Duration};

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let chrome = env::args().nth(1).ok_or("missing local executable")?;
    let config = BrowserConfig::builder().chrome_executable(chrome).build()?;
    let (mut browser, mut handler) = Browser::launch(config).await?;
    let handle = tokio::spawn(async move {
        while let Some(event) = handler.next().await {
            if event.is_err() { break; }
        }
    });
    let result = async {
        let page = browser.new_page("http://127.0.0.1:18780/").await?;
        page.find_element("#button").await?.click().await?;
        let html = page.content().await?;
        assert!(html.contains("id=\"result\">ZEIBAEL-CHROMEY-CLICKED</"), "DOM not updated: {}", html);
        println!("ZEIBAEL_CHROMEY=PASS local DOM click and extraction");
        Ok::<(), Box<dyn Error>>(())
    };
    let result = tokio::time::timeout(Duration::from_secs(30), result).await;
    browser.close().await?;
    handle.abort();
    result??;
    Ok(())
}
